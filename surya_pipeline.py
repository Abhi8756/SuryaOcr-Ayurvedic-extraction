"""
Standalone, resumable book OCR pipeline for Surya (llama.cpp backend), Windows-safe.

Put this file next to the input_pdfs/ and extracted_texts/ folders and run:

    python surya_pipeline.py --check          # verify setup, show which books are pending
    python surya_pipeline.py --test 3         # OCR 3 pages of the first pending book
    python surya_pipeline.py                  # OCR every pending book

Every page is saved as soon as it is done. If the run stops for any reason,
run the same command again and it continues from the first missing page.
"""

import argparse
import ctypes
import json
import os
import re
import subprocess
import sys
import time
import traceback
import unicodedata
from datetime import datetime
from pathlib import Path

# Must be set before anything from surya is imported.
os.environ.setdefault("SURYA_INFERENCE_BACKEND", "llamacpp")
# Surya's default is 8 parallel slots, which can exhaust memory on a desktop GPU.
os.environ.setdefault("SURYA_INFERENCE_PARALLEL", "4")

SCRIPT_DIR = Path(__file__).resolve().parent
DPI = 192  # Surya's recommended resolution for recognition
MIN_DONE_BYTES = 2000  # a smaller "finished" output is treated as a failed run


# --------------------------------------------------------------------------
# Logging
# --------------------------------------------------------------------------
LOG_FILE = None


def log(message):
    line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}"
    print(line, flush=True)
    if LOG_FILE:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")


# --------------------------------------------------------------------------
# Windows fix for Surya's server process handling
# --------------------------------------------------------------------------
def _pid_alive(pid):
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(0x1000, False, int(pid))  # QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    finally:
        kernel32.CloseHandle(handle)


def patch_surya_for_windows():
    """os.kill(pid, 0) and os.WNOHANG do not work on Windows; replace both users."""
    if os.name != "nt":
        return
    try:
        from surya.inference.backends import spawn
    except ImportError:
        log("WARNING: surya.inference.backends.spawn not found; Windows patch skipped")
        return

    def stop_process(pid, name):
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        log(f"Stopped {name} server (pid {pid})")

    def server_is_alive(handle):
        if handle.cleanup_kind == "process" and handle.pid:
            return _pid_alive(handle.pid)
        return True

    for name, func in (("_stop_process", stop_process), ("_server_is_alive", server_is_alive)):
        if hasattr(spawn, name):
            setattr(spawn, name, func)
        else:
            log(f"WARNING: this Surya version has no {name}; Windows patch incomplete")


# --------------------------------------------------------------------------
# Book discovery
# --------------------------------------------------------------------------
def safe_name(name):
    name = re.sub(r'[<>:"/\\|?*]', "_", name).strip().rstrip(".")
    return name.replace(" ", "_")[:80]


def squash(name):
    return "".join(
        ch for ch in name.lower()
        if ch.isalnum() or unicodedata.category(ch).startswith("M")
    )


def find_books(input_dir, manifest_path):
    """Return [{id, name, pdf}] for every PDF, using the manifest for IDs if present."""
    manifest = {}
    if manifest_path.exists():
        for entry in json.loads(manifest_path.read_text(encoding="utf-8")):
            manifest[squash(Path(entry["pdf_file"]).stem)] = entry

    books = []
    used = {e["book_id"] for e in manifest.values()}
    counter = 1
    for pdf in sorted(input_dir.glob("*.pdf"), key=lambda p: squash(p.stem)):  # ignores - _ and spaces
        entry = manifest.get(squash(pdf.stem))
        if entry:
            book_id, name = entry["book_id"], entry["book_name"]
        else:
            while f"BOOK{counter:03d}" in used:
                counter += 1
            book_id, name = f"BOOK{counter:03d}", pdf.stem
            used.add(book_id)
        books.append({"id": book_id, "name": name, "pdf": pdf})
    # Manifest books in ID order (AYU003, AYU004, ...), then any others by title.
    return sorted(books, key=lambda b: (b["id"].startswith("BOOK"), b["id"]))


def existing_output(book, output_dir):
    """Return the file/folder proving this book was already extracted, else None."""
    keys = {squash(book["name"]), squash(book["pdf"].stem)} - {""}
    for item in output_dir.iterdir():
        # "AYU001_Title", "Title_1712345678.txt" -> "title"
        label = item.stem if item.is_file() else item.name
        label = re.sub(r"^(AYU|BOOK)\d+_", "", label)
        label = re.sub(r"(_FULL)?(_\d{9,})?$", "", label)
        if squash(label) not in keys:
            continue
        if item.is_file():
            if item.suffix.lower() in (".txt", ".md") and item.stat().st_size >= MIN_DONE_BYTES:
                return item
        else:
            for full in item.glob("*_FULL.txt"):
                if full.stat().st_size >= MIN_DONE_BYTES:
                    return full
    return None


# --------------------------------------------------------------------------
# OCR
# --------------------------------------------------------------------------
def block_to_text(html):
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html or "", "html.parser")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for cell in soup.find_all(["td", "th"]):
        cell.append("\t")
    for row in soup.find_all(["tr", "li", "p"]):
        row.append("\n")
    return re.sub(r"\n{3,}", "\n\n", soup.get_text()).strip()


class Engine:
    def __init__(self):
        self.manager = None
        self.predictor = None

    def start(self):
        from surya.inference import SuryaInferenceManager
        from surya.recognition import RecognitionPredictor

        log("Starting the model server (the first start can take several minutes)...")
        self.manager = SuryaInferenceManager()
        self.manager.start()
        self.predictor = RecognitionPredictor(self.manager)
        log("Model server ready")

    def stop(self):
        if self.manager:
            try:
                self.manager.stop()
            except Exception as e:
                log(f"WARNING: could not stop server cleanly: {e}")
        self.manager = self.predictor = None

    def restart(self):
        log("Restarting the model server...")
        self.stop()
        time.sleep(5)
        self.start()

    def ocr(self, images):
        """Return one (ok, text, blocks) tuple per image."""
        try:
            pages = self.predictor(images, full_page=True)
        except Exception as e:
            log(f"OCR error: {e}")
            return [(False, "", [])] * len(images)

        results = []
        for image, page in zip(images, pages):
            blocks, texts, failed = [], [], False
            for block in page.blocks:
                failed = failed or getattr(block, "error", False)
                if block.skipped:
                    continue
                text = block_to_text(block.html)
                if text:
                    texts.append(text)
                    blocks.append({"label": block.label, "html": block.html})
            # A dead server yields empty pages, so only accept "empty" if the page is blank.
            if not page.blocks and not is_blank(image):
                failed = True
            results.append((not failed, "\n\n".join(texts), blocks))
        return results


def is_blank(image):
    histogram = image.convert("L").histogram()
    dark = sum(histogram[:200])
    return dark / (image.width * image.height) < 0.002


def render(doc, index):
    from PIL import Image

    pix = doc[index].get_pixmap(dpi=DPI, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def write_atomic(path, content):
    temp = path.with_name(path.name + ".tmp")
    with open(temp, "w", encoding="utf-8") as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


def process_book(engine, book, output_dir, chunk_size, page_limit=None):
    import pymupdf

    stem = f"{book['id']}_{safe_name(book['name'])}"
    if not page_limit:
        # IDs can shift if PDFs are added or removed, so resume an earlier folder by title.
        title = re.compile(rf"(AYU|BOOK)\d+_{re.escape(safe_name(book['name']))}")
        earlier = sorted(d.name for d in output_dir.iterdir() if d.is_dir() and title.fullmatch(d.name))
        if earlier:
            stem = earlier[0]
            book = {**book, "id": stem.split("_", 1)[0]}
    book_dir = output_dir / (f"_TEST_{stem}" if page_limit else stem)
    book_dir.mkdir(parents=True, exist_ok=True)

    def txt_path(number):
        return book_dir / f"{stem}_page_{number:04d}.txt"

    doc = pymupdf.open(book["pdf"])
    total = len(doc) if not page_limit else min(page_limit, len(doc))
    todo = [n for n in range(1, total + 1) if not txt_path(n).exists()]
    log(f"{book['name']}: {total} pages, {total - len(todo)} already saved, {len(todo)} to do")

    def save(number, text, blocks, ok):
        meta = {
            "book_id": book["id"],
            "book_name": book["name"],
            "page_number": number,
            "text": text,
            "blocks": blocks,
            "needs_review": not ok,
            "extraction_date": datetime.now().isoformat(),
        }
        write_atomic(txt_path(number).with_suffix(".json"), json.dumps(meta, ensure_ascii=False, indent=2))
        write_atomic(txt_path(number), text)  # written last: its presence marks the page done

    started, finished, bad_in_a_row = time.time(), 0, 0
    for start in range(0, len(todo), chunk_size):
        numbers = todo[start : start + chunk_size]
        images = [render(doc, n - 1) for n in numbers]
        retry = []
        for number, image, (ok, text, blocks) in zip(numbers, images, engine.ocr(images)):
            if ok:
                save(number, text, blocks, True)
                bad_in_a_row = 0
            else:
                retry.append((number, image))

        if retry:
            log(f"Retrying pages {[n for n, _ in retry]} one at a time")
            engine.restart()
            for number, image in retry:
                ok, text, blocks = engine.ocr([image])[0]
                if ok or text:
                    save(number, text, blocks, ok)
                if ok:
                    bad_in_a_row = 0
                else:
                    log(f"Page {number} failed again ({'partial text saved' if text else 'no text'})")
                    bad_in_a_row += 1
                    if bad_in_a_row >= 5:
                        raise RuntimeError("5 pages failed in a row; the model server is not working")
                    engine.restart()

        finished += len(numbers)
        per_page = (time.time() - started) / finished
        eta = per_page * (len(todo) - finished) / 60
        log(f"  {finished}/{len(todo)} pages, {per_page:.1f} s/page, about {eta:.0f} min left for this book")
    doc.close()

    missing = [n for n in range(1, total + 1) if not txt_path(n).exists()]
    review = [
        n
        for n in range(1, total + 1)
        if n not in missing
        and json.loads(txt_path(n).with_suffix(".json").read_text(encoding="utf-8"))["needs_review"]
    ]
    if missing:
        log(f"INCOMPLETE: pages {missing} have no text. Run the script again to retry them.")
        return False

    full = "\n\n".join(
        f"--- Page {n} ---\n{txt_path(n).read_text(encoding='utf-8')}" for n in range(1, total + 1)
    )
    write_atomic(book_dir / f"{stem}_FULL.txt", full)
    log(f"DONE: {book_dir / (stem + '_FULL.txt')}")
    if review:
        log(f"Check these pages by eye (possibly partial): {review}")
    return True


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def check_environment():
    ok = True
    log(f"Python {sys.version.split()[0]} at {sys.executable}")
    for module in ("surya", "pymupdf", "PIL", "bs4"):
        try:
            __import__(module)
        except Exception as e:
            log(f"MISSING: {module} ({e})")
            ok = False
    if not ok:
        return False
    try:
        from importlib.metadata import version

        log(f"surya-ocr {version('surya-ocr')}")
    except Exception:
        log("surya-ocr version unknown (not installed with pip)")
    try:
        from surya.inference.backends.llamacpp import _resolve_llama_server_binary

        log(f"llama-server: {_resolve_llama_server_binary()}")
    except ImportError as e:
        log(f"MISSING: this Surya version is too old or different for this script ({e})")
        ok = False
    except Exception as e:
        log(f"MISSING: {e}")
        ok = False
    return ok


def main():
    global LOG_FILE
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, default=SCRIPT_DIR / "input_pdfs")
    parser.add_argument("--output", type=Path, default=SCRIPT_DIR / "extracted_texts")
    parser.add_argument("--check", action="store_true", help="verify setup and list books; no OCR")
    parser.add_argument("--test", type=int, metavar="N", help="OCR only N pages of the first pending book")
    parser.add_argument("--skip", action="append", default=[], metavar="TEXT",
                        help="skip PDFs whose file name contains TEXT (repeatable)")
    parser.add_argument("--chunk", type=int, default=8, help="pages held in memory at once")
    args = parser.parse_args()

    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if not args.input.is_dir():
        sys.exit(f"Input folder not found: {args.input}  (use --input)")
    args.output.mkdir(parents=True, exist_ok=True)
    LOG_FILE = args.output / "pipeline.log"

    environment_ok = check_environment()

    pending = []
    log(f"Books in {args.input}:")
    for book in find_books(args.input, SCRIPT_DIR / "books_manifest.json"):
        done = existing_output(book, args.output)
        if done:
            log(f"  DONE     {book['pdf'].name}  (found {done.name})")
        elif any(s.lower() in book["pdf"].name.lower() for s in args.skip):
            log(f"  SKIPPED  {book['id']}  {book['pdf'].name}")
        else:
            log(f"  PENDING  {book['id']}  {book['pdf'].name}")
            pending.append(book)

    if args.check:
        log("Check passed" if environment_ok else "Check FAILED, see MISSING lines above")
        return 0 if environment_ok else 1
    if not environment_ok:
        return 1
    if not pending:
        log("Nothing to do")
        return 0

    if os.name == "nt":  # keep the PC awake while this runs
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)

    patch_surya_for_windows()
    engine = Engine()
    failed = []
    try:
        engine.start()
        for book in pending[:1] if args.test else pending:
            try:
                if not process_book(engine, book, args.output, max(1, args.chunk), args.test):
                    failed.append(book["pdf"].name)
            except KeyboardInterrupt:
                raise
            except Exception as e:
                log(f"FAILED {book['pdf'].name}: {e}\n{traceback.format_exc()}")
                failed.append(book["pdf"].name)
                engine.restart()
    except KeyboardInterrupt:
        log("Stopped by user. Run the same command again to resume.")
        return 130
    except Exception as e:
        log(f"FATAL: {e}\n{traceback.format_exc()}")
        return 1
    finally:
        engine.stop()

    log(f"Finished. Books with problems: {failed or 'none'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
