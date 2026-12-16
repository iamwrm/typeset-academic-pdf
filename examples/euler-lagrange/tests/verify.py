"""Check the worked article, its optional review and the six numerical examples."""
from pathlib import Path
import contextlib, io, os, runpy
import fitz


def text(page):
    return "".join(page.get_text().split())


os.chdir(Path(__file__).resolve().parents[1])
current = fitz.open("build/main.pdf")
assert len(current) == 10 and len(current.get_toc()) == 33
print("10 pages, 33 bookmarks")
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

documents = [current]
if Path("build/paper-diff.pdf").exists():
    review = fitz.open("build/paper-diff.pdf")
    assert [row[:2] for row in current.get_toc()] == [row[:2] for row in review.get_toc()]
    documents.append(review)

for doc in documents:
    body = "".join(text(page) for page in doc)
    for key in [
        "0.1导读", "回到开头的比赛", "图1.1.1.1", "图1.1.3.1", "每一段的用时",
        "代码1.2.1.1", "代码1.3.1.1", "代码1.3.4.1", "代码1.4.3.1", "图1.4.3.2",
        "图2.1.2.1", "代码2.1.2.2", "代码2.3.2.1", "0.5829", "零秒", "不能忽略倾斜",
    ]:
        assert key in body, (doc.name, key)
    print(f"{doc.name}: derivations, captions and vertical track example verified.")
