"""Fetch only RDD2022/India.zip (0.53 GB) from the 13.3 GB figshare outer zip (which holds one zip per country) using HTTP range reads, then extract it.
Usage: python fetch_rdd2022_india.py OUT_DIR
Figshare presigned URLs expire in ~10 s, so the redirect is re-resolved per request.
"""
import io, sys, zipfile, urllib.request, os, time

SRC = "https://ndownloader.figshare.com/files/38030910"
SIZE = 13264172619

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None

def resolve():
    op = urllib.request.build_opener(NoRedirect)
    try:
        op.open(SRC)
    except urllib.error.HTTPError as e:
        return e.headers["Location"]
    raise RuntimeError("no redirect")

class RangeFile(io.RawIOBase):
    def __init__(self): self.pos = 0; self.cache = (0, b"")
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else SIZE + off
        return self.pos
    def read(self, n=-1):
        if n < 0 or self.pos + n > SIZE: n = SIZE - self.pos
        if n <= 0: return b""
        s, buf = self.cache
        if s <= self.pos and self.pos + n <= s + len(buf):
            d = buf[self.pos - s:self.pos - s + n]; self.pos += n; return d
        want = max(n, 1 << 20)  # read ahead 1 MiB
        end = min(self.pos + want, SIZE) - 1
        for attempt in range(5):
            try:
                req = urllib.request.Request(resolve(), headers={"Range": f"bytes={self.pos}-{end}"})
                with urllib.request.urlopen(req, timeout=60) as r: buf = r.read()
                break
            except Exception as e:
                if attempt == 4: raise
                time.sleep(2 * (attempt + 1))
        self.cache = (self.pos, buf)
        d = buf[:n]; self.pos += len(d); return d
    def readinto(self, b):
        d = self.read(len(b)); b[:len(d)] = d; return len(d)

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
z = zipfile.ZipFile(io.BufferedReader(RangeFile(), 1 << 20))
info = z.getinfo("RDD2022/India.zip")
dest = os.path.join(out, "India.zip")
with z.open(info) as s, open(dest, "wb") as d:
    while chunk := s.read(1 << 22): d.write(chunk)
with zipfile.ZipFile(dest) as iz:
    root = os.path.realpath(out)
    for m in iz.infolist():  # zip-slip guard
        if not os.path.realpath(os.path.join(root, m.filename)).startswith(root + os.sep): raise SystemExit("unsafe path " + m.filename)
    iz.extractall(out)
print("done")
