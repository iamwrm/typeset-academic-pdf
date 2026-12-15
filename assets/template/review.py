"""Compare two trusted, structured article projects. Keep review files separate."""
from pathlib import Path
from difflib import SequenceMatcher
import argparse, os, re, subprocess

def diff(a, b):
    return SequenceMatcher(None, a, b, autojunk=False).get_opcodes()

def escape(s):
    chars = {'\\':r'\textbackslash{}', '^':r'\textasciicircum{}',
             '~':r'\textasciitilde{}',' ':r'\ '}
    return ''.join(chars.get(c, '\\'+c if c in '{}%#_$&' else c) for c in s.expandtabs(4))

def read(root, name):
    p=(root / name).resolve()
    if root not in p.parents:
        raise ValueError('Project-relative paths only')
    return p.read_text(encoding='utf8')

def sections(root):
    def include(m):
        return '\n'+read(root,m[1]+('' if m[1].endswith('.tex') else '.tex'))+'\n'
    s=read(root,'main.tex').split(r'\begin{document}',1)[1].split(r'\end{document}',1)[0]
    s=re.sub(r'\\input\{(sections/[^}]+)\}',include,s)
    s=re.sub(r'(?m)^\s*(?:%[^\n]*|\\(?:newpage|clearpage|smallskip|medskip))\s*$','\n',s)
    hs=list(re.finditer(r'(?m)^\\((?:sub){0,2}section)\{([^{}]+)\}(?:\\label\{([^{}]+)\})?',s))
    if not hs:
        raise ValueError('Use numbered headings on their own lines')
    result=[]
    path=[]; nums=[0,0,0]
    for i,m in enumerate(hs):
        level=m[1].count('sub')
        nums[level]+=1
        nums[level+1:]=[0]*(2-level)
        path=path[:level]+[m[2]]
        key=m[3] or '/'.join(path)
        title='.'.join(map(str,nums[:level+1]))+r'\quad '+m[2]
        body=s[m.end():hs[i+1].start() if i+1<len(hs) else len(s)]
        items=blocks(body,root)
        ordinal=0
        for j,(kind,value,cap) in enumerate(items):
            if kind=='text' and value.startswith(r'\figcap{'): ordinal+=1
            if kind=='code':
                ordinal+=1
                number='.'.join(map(str,nums[:level+1]+[ordinal]))
                items[j]=(kind,value,'代码 '+number+r'\quad '+cap)
        result.append((key,title,items))
    if len({v[0] for v in result})!=len(result):
        raise ValueError('Use unique heading labels or titles')
    return result

def blocks(body,root):
    # Keep a formula or listing atomic. Never execute source listings.
    pat=r'(\\begin\{equation\*?\}.*?\\end\{equation\*?\}|\\\[.*?\\\]|\\example\{[^}]+\}\{[^}]*\}|\\begin\{Verbatim\}.*?\\end\{Verbatim\})'
    items=[]
    for part in re.split(pat,body,flags=re.S):
        t=part.strip()
        if not t: continue
        if t.startswith(r'\example{'):
            key,cap=re.findall(r'\{([^}]*)\}',t)
            items.append(('code',read(root,'examples/'+key+'.py').rstrip('\n'),cap))
        elif t.startswith(r'\begin{Verbatim}'):
            items.append(('code',t.split('}',1)[1].split(r'\end{Verbatim}')[0].strip('\n'),''))
        elif t.startswith((r'\begin{equation',r'\[')):
            eq=re.sub(r'\\(?:begin|end)\{equation\*?\}|\\\[|\\\]|\\label\{[^}]+\}','',t)
            items.append(('math',eq.strip(),''))
        else:
            for line in t.splitlines():
                line=line.strip()
                if line:
                    items.append(('text',line,''))
    return items

def pair(left,right):
    return r'\pair{'+left+'}{'+right+'}' if side else left+'\n'+right

def block(t,old):
    if not t: return ''
    if t[0]=='math': val=r'\centering$\displaystyle '+t[1]+'$'
    else: val=t[1]
    return (r'\deletedblock{' if old else r'\addedblock{')+val+'}'

def inline(a,b):
    # Limit A to small prose edits, protecting inline math as whole tokens.
    if any(c in a+b for c in '%#') or a.count('$')%2 or b.count('$')%2:
        return None
    token=lambda s: re.findall(r'\$[^$]*\$|[a-zA-Z0-9]+|.',s)
    x,y=token(a),token(b)
    # Merge short adjacent edits to avoid single Chinese characters between marks.
    start=0
    while start<min(len(x),len(y)) and x[start]==y[start]: start+=1
    end=0
    while end<min(len(x),len(y))-start and x[-1-end]==y[-1-end]: end+=1
    i,j=len(x)-end,len(y)-end
    if max(i-start,j-start)<=14:
        ops=[('equal',0,start,0,start),('replace',start,i,start,j),('equal',i,len(x),j,len(y))]
    else:
        ops=diff(x,y)
    if any(c in re.sub(r'\$[^$]*\$', '', a+b) for c in '\\{}&_~^'): return None
    if sum(max(j-i,l-k) for op,i,j,k,l in ops if op!='equal')>max(3,.64*max(len(x),len(y))):
        return None
    if sum(op!='equal' for op,*_ in ops)>2: return None
    left=[]; right=[]; mixed=[]
    for op,i,j,k,l in ops:
        u,v=''.join(x[i:j]),''.join(y[k:l])
        if op=='equal':
            left.append(u);right.append(u);mixed.append(u)
        else:
            if max(len(u),len(v))>20 or '$' in u+v: return None
            u=r'\removed{'+u+'}' if u else ''
            v=r'\added{'+v+'}' if v else ''
            left.append(u);right.append(v);mixed.extend([u,v])
    return pair(''.join(left),''.join(right)) if side else r'\allowbreak{}'.join(v for v in mixed if v)

def code(a,b):
    x=a[1].splitlines() if a else []
    y=b[1].splitlines() if b else []
    def row(tag,i,s):
        color,sign={'-':('del','$-$'),'+':('add','$+$'),' ':('white','')}[tag]
        return r'\revline{'+color+'}{'+sign+'}{'+str(i+1)+'}{'+escape(s)+'}'
    def box(rows):
        if not rows: return ''
        return r'\begin{codeframe}\small'+'\n'+'\n'.join(rows)+r'\end{codeframe}'
    left=[];right=[];both=[]
    for op,i,j,k,l in diff(x,y):
        equal=op=='equal'
        u=[row(' ' if equal else '-',n,x[n]) for n in range(i,j)]
        v=[row(' ' if equal else '+',n,y[n]) for n in range(k,l)]
        left.extend(u);right.extend(v);both.extend(v if equal else u+v)
    cap=(b or a)[2]
    result=pair(box(left),box(right)) if side else box(both)
    if cap and not (a and b and a[2]!=b[2]): result+=r'\par\nobreak{\centering\small '+cap+r'\par}'
    if a and b and a[2]!=b[2]:
        result+=pair(block(('text',a[2]),True),block(('text',b[2]),False))
    return result

def edit(a,b):
    if a and b and a[0]!=b[0]: return edit(a,None)+'\n'+edit(None,b)
    if (a or b)[0]=='code': return code(a,b)
    if a and b and a[0]=='text':
        s=inline(a[1],b[1])
        if s: return s
    return pair(block(a,True),block(b,False))

def align(x,y,headings=False):
    keys = (lambda a:a[0]) if headings else (lambda a:a)
    from itertools import zip_longest
    for op,i,j,k,l in diff(list(map(keys,x)),list(map(keys,y))):
        if op=='replace' and headings and not side:
            yield from ((v,None) for v in x[i:j])
            yield from ((None,v) for v in y[k:l])
        else:
            yield from zip_longest(x[i:j],y[k:l])


def report(old,new):
    for a,b in align(sections(old),sections(new),headings=True):
        if a==b: continue
        if a and b and a[1]==b[1]:
            yield r'\revheading{'+a[1]+'}'
        else:
            heading=lambda s: ('text',r'\textbf{'+s[1]+'}') if s else None
            yield r'\par\medskip '+pair(block(heading(a),True),block(heading(b),False))
        if a and b and a[0]!=b[0]:
            from itertools import zip_longest
            for u,v in zip_longest(a[2],b[2]):
                if (u or v)[0]=='code': yield code(u,v)
                else: yield pair(block(u,True),block(v,False))
            continue
        for u,v in align(a[2] if a else [],b[2] if b else []):
            if u!=v: yield edit(u,v)

# Full-document review retains the current article's structure and live counters.
def document(root):
    main = read(root, 'main.tex')
    pre, body = main.split(r'\begin{document}', 1)
    def expand(m):
        name = m[1]
        return read(root, name if name.endswith('.tex') else name+'.tex').rstrip()
    body = re.sub(r'\\input\{(sections/[^}]+)\}', expand, body)
    return pre, body.split(r'\end{document}',1)[0]

def units(body,root):
    # Keep displays and listings whole. Reproduce unchanged source verbatim.
    pattern = (r'(?ms)^\\begin\{equation\*?\}.*?\\end\{equation\*?\}'
               r'|^\\\[.*?\\\]|^\\begin\{Verbatim\}.*?\\end\{Verbatim\}'
               r'|^[^\n]+|^$')
    numbers=[0,0,0]
    ordinal=0
    for match in re.finditer(pattern,body):
        raw=match[0]
        t=raw.strip()
        if not t:
            yield ('layout','','',())
            continue
        h=re.fullmatch(r'\\((?:sub){0,2}section)\{([^{}]*)\}(.*)',t)
        ex=re.fullmatch(r'\\example\{([^{}]+)\}\{(.*)\}',t)
        if h:
            level=h[1].count('sub')
            numbers[level]+=1
            numbers[level+1:]=[0]*(2-level)
            ordinal=0
            yield ('heading', raw, '.'.join(map(str,numbers[:level+1])), h.groups())
        elif ex:
            ordinal+=1
            listing=read(root,'examples/'+ex[1]+'.py').rstrip('\n')
            number='.'.join(map(str,[v for v in numbers if v]+[ordinal]))
            yield ('listing',raw,listing,(ex[1],ex[2],number))
        elif t.startswith(r'\begin{Verbatim}'):
            yield ('verbatim',raw,t.split('}',1)[1].strip('\n').split(r'\end{Verbatim}')[0].rstrip('\n'),())
        elif t.startswith((r'\begin{equation',r'\[')):
            eq=re.sub(r'\\(?:begin|end)\{equation\*?\}|\\\[|\\\]|\\label\{[^}]+\}','',t)
            yield ('math',raw,eq.strip(),())
        elif t.startswith((r'\figcap',r'\codecaption')):
            ordinal+=1
            yield ('layout',raw,'',())
        elif t.startswith((r'\begin',r'\end',r'\noindent\begin',r'\input',r'\newpage',
                           r'\clearpage',r'\par',r'\smallskip',r'\medskip',r'\vspace',
                           r'\bigskip',r'\label','%','{')):
            yield ('layout',raw,'',())
        else:
            yield ('text',raw,raw,())

def mark_one(item,old):
    kind,raw,value,meta=item
    if kind=='layout':
        # Preserve explicit page breaks in the new manuscript.
        return '' if old else raw
    if kind=='heading':
        cmd,title,tail=meta
        if old:
            return r'\deletedblock{\textbf{'+value+r'\quad '+title+'}}'
        return '\\'+cmd+r'{\texorpdfstring{\added{'+title+'}}{'+title+'}}'+tail
    if kind=='math' and not old and raw.startswith(r'\begin{equation}'):
        # A deleted formula never advances the current numbering.
        labels=''.join(re.findall(r'\\label\{[^}]+\}',raw))
        return (r'\begin{equation}'+labels+r'\colorbox{add}{$\displaystyle '+value+
                r'$}\end{equation}')
    if kind in ('listing','verbatim'):
        return mark_listing(item,None) if old else mark_listing(None,item)
    value=re.sub(r'\\label\{[^}]+\}','',value) if old else value
    return block((kind,value),old)

def mark_listing(a,b):
    def snippet(t):
        return ('code',t[2],'') if t else None
    result=code(snippet(a),snippet(b))
    if (b or a)[0]=='verbatim':
        result=result.replace(r'\begin{codeframe}',r'\begingroup').replace(r'\end{codeframe}',r'\endgroup')
        return result
    if b:
        key,cap,_=b[3]
        if a and a[3][1]!=cap:
            cap=r'\removed{'+a[3][1]+r'}\added{'+cap+'}'
        result+=r'\codecaption{'+key+'}{'+cap+'}'
    else:
        result+=r'\deletedblock{代码 '+a[3][2]+r'\quad '+a[3][1]+'}'
    return r'\par\smallskip\noindent\begin{minipage}{\linewidth}'+result+r'\end{minipage}\par\smallskip'

def full_review(old,new):
    from itertools import zip_longest
    pre,body=document(new)
    a=list(units(document(old)[1],old))
    b=list(units(body,new))
    def signature(x):
        return (x[0],x[1],x[2] if x[0]=='listing' else '')
    # Use the clean title, abstract, figures and all unmodified source lines.
    out=[pre,r'\input{revision}',r'\begin{document}']
    for op,i,j,k,l in diff(list(map(signature,a)),list(map(signature,b))):
        if op=='replace' and j==i+1 and a[i][0]=='text':
            # A paragraph may be split around an insertion. Mark only the new sentences.
            same=[n for n in range(k,l) if b[n][0]=='text']
            if len(same)>1 and all(t[0]=='text' or not t[1] for t in b[k:l]):
                oldtext=a[i][1]
                first,last=b[same[0]][1],b[same[-1]][1]
                if oldtext.endswith(last) and first.startswith(oldtext[:-len(last)]):
                    prefix=oldtext[:-len(last)]
                    out.append(prefix)
                    if first[len(prefix):]:
                        out.append(block(('text',first[len(prefix):]),False))
                    out.extend(mark_one(t,False) for t in b[same[0]+1:same[-1]])
                    out.append(last)
                    continue
        if op=='equal':
            out.extend(t[1] for t in b[k:l])
            continue
        for x,y in zip_longest(a[i:j],b[k:l]):
            if x and y and x[0]==y[0]:
                if x[0]=='text':
                    short=inline(x[2],y[2])
                    if short:
                        out.append(r'{\raggedright '+short+r'\par}')
                        continue
                if x[0] in ('listing','verbatim'):
                    out.append(mark_listing(x,y))
                    continue
            if x: out.append(mark_one(x,True))
            if y: out.append(mark_one(y,False))
    out.append(r'\end{document}')
    source='\n'.join(out)+'\n'
    hints=new/'review-breaks.txt'
    if hints.exists():
        for anchor in hints.read_text(encoding='utf8').splitlines():
            if anchor=='!flow':
                source=source.replace('\n'+r'\newpage'+'\n','\n')
            elif anchor and source.count(anchor)==1:
                source=source.replace(anchor, r'\newpage'+'\n'+anchor)
    return source

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous',type=Path)
    parser.add_argument('--side-by-side', action='store_true')
    args=parser.parse_args()
    root=Path(__file__).resolve().parent
    previous=args.previous.resolve()
    side=args.side_by_side
    os.chdir(root)
    out=Path('build');out.mkdir(exist_ok=True)
    job='paper-side' if side else 'paper-diff'
    tex=out/(job+'.tex')
    if side:
        changes=list(report(previous,root))
        if not changes: raise SystemExit('No changes in supported sections.')
        source=[r'\documentclass[11pt,a4paper,landscape]{article}',
                r'\input{layout}\input{revision}\begin{document}\setlength{\parindent}{0pt}',
                r'{\LARGE\bfseries 修订对照}\hfill{\small\color{oldink}$-$ 删除}\qquad{\small\color{newink}$+$ 新增}\par\medskip\hrule\medskip',
                r'\pair{\textbf{原稿}}{\textbf{修订稿}}',*changes,r'\end{document}']
        content='\n'.join(source[:3])+'\n'+'\n\\par\\smallskip\n'.join(source[3:])+'\n'
    else:
        content=full_review(previous,root)
    tex.write_text(content,encoding='utf8')
    for _ in range(1 if side else 2):
        subprocess.run(['xelatex','-no-shell-escape','-file-line-error','-interaction=batchmode',
                        '-halt-on-error','-output-directory=build',str(tex)],check=True)
    for line in (out/(job+'.log')).read_text(errors='replace').splitlines():
        if any(k in line for k in ('Missing character','Overfull','undefined references')):
            raise SystemExit(line)
    print((out/(job+'.pdf')).resolve())
