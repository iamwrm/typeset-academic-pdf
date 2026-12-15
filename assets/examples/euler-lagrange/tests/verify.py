"""Check text, outline, typeset appearance and examples against the original."""
from pathlib import Path
import contextlib, io, os, runpy
import fitz

os.chdir(Path(__file__).resolve().parents[1])
original = fitz.open("tests/reference.pdf")
current = fitz.open("build/main.pdf")
assert len(original) == len(current) == 10
assert current.get_toc() == original.get_toc() and len(current.get_toc()) == 33
print("10 pages, 33 matching bookmarks")
for old, new in zip(original, current):
    text = lambda p: "".join(p.get_text().split())
    assert text(old) == text(new), new.number+1
    a, b = [p.get_pixmap(dpi=120, colorspace=fitz.csGRAY) for p in (old, new)]
    assert a.width == b.width and a.height == b.height
    diff = sum(x != y for x, y in zip(a.samples, b.samples))
    print(f"Page {new.number+1}: same text, {diff} changed grayscale pixels of {a.width*a.height}")
    assert diff == 0, "Rendering differs from reference. Check TeX and PyMuPDF versions."
out = io.StringIO()
with contextlib.redirect_stdout(out):
    env = {}
    for name in ("perturb","variation","check","solve","cost","compare"):
        env = runpy.run_path("examples/"+name+".py",init_globals=env)
assert out.getvalue().splitlines() == [
    "0.6386 0.5965","sqrt(2)/(2*sqrt(g)*sqrt(y)*sqrt(p**2 + 1))","-0.106425",
    "2.412 0.5729","0.5829","0.6386","0.6076","4 0.585343","16 0.583037",
    "64 0.582904","256 0.582896"]
assert abs(env["X"]-1)<1e-12 and abs(env["Y"]-1)<1e-12
assert [round(env["G"](.8,n),6) for n in (4,16,64,2000)]==[.596420,.596457,.596470,.596471]
assert abs(env["G"](0)-2/(9.81**.5))<1e-12
print("All six examples passed. Cycloid ends at (1,1).")

if Path("build/paper-diff.pdf").exists():
    review=fitz.open("build/paper-diff.pdf")
    assert [(a,b) for a,b,c in current.get_toc()]==[(a,b) for a,b,c in review.get_toc()]
    for doc in [current,review]:
        body="".join(text(p) for p in doc)
        for key in ["0.1导读","回到开头的比赛","图1.1.1.1","图1.1.3.1","每一段的用时","代码1.2.1.1","代码1.3.1.1","代码1.3.4.1","代码1.4.3.1","图1.4.3.2","图2.1.2.1","代码2.1.2.2","代码2.3.2.1","0.5829"]:
            assert key in body,key
        assert "零秒" in body and "不能忽略倾斜" in body
    print("Both derivations, all captions and the vertical track example verified.")
