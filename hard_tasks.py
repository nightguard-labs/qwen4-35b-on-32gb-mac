# Hard coding tasks. Each: (name, prompt, tests, reference). Tests are verified against the reference before use.
T = []
T.append(("expr", "Write Python function calc(s) that evaluates an arithmetic expression string with integers, + - * /, parentheses, unary minus and spaces, without using eval or exec. Normal precedence, left associative, / truncates toward zero. Reply with one python code block only.",
"""assert calc('1+2*3')==7
assert calc('(1+2)*3')==9
assert calc('10-4-3')==3
assert calc('7/-2')==-3
assert calc('-7/2')==-3
assert calc('2*-3')==-6
assert calc('-(3+4)*2')==-14
assert calc(' 100 / 7 / 2 ')==7
assert calc('--5')==5
assert calc('((2))')==2
assert calc('2-(-(-3))')==-1
assert calc('1000000007*1000000009')==1000000016000000063
""", """
import re
def calc(s):
    t=re.findall(r'\\d+|[-+*/()]',s); p=[0]
    def peek(): return t[p[0]] if p[0]<len(t) else None
    def take(): p[0]+=1; return t[p[0]-1]
    def expr():
        v=term()
        while peek() in ('+','-'):
            v = v+term() if take()=='+' else v-term()
        return v
    def term():
        v=un()
        while peek() in ('*','/'):
            if take()=='*': v*=un()
            else:
                d=un(); q=abs(v)//abs(d); v=q if (v>=0)==(d>0) else -q
        return v
    def un():
        if peek()=='-': take(); return -un()
        if peek()=='(': take(); v=expr(); take(); return v
        return int(take())
    return expr()
"""))
T.append(("regex", "Write Python function is_match(s, p): whole-string regex matching where '.' matches any one character and 'x*' matches zero or more of the preceding element. Do not use the re module. It must be fast for long inputs. Reply with one python code block only.",
"""for s,p,r in [('aa','a',False),('aa','a*',True),('ab','.*',True),('aab','c*a*b',True),('mississippi','mis*is*p*.',False),('','a*b*',True),('a','ab*',True),('abc','.*c',True),('abcd','.*c',False),('aaa','ab*a*c*a',True)]: assert is_match(s,p)==r
assert is_match('a'*40+'b','a*'*12+'c')==False
""", """
from functools import lru_cache
def is_match(s,p):
    @lru_cache(None)
    def m(i,j):
        if j==len(p): return i==len(s)
        f=i<len(s) and p[j] in (s[i],'.')
        if j+1<len(p) and p[j+1]=='*': return m(i,j+2) or (f and m(i+1,j))
        return f and m(i+1,j+1)
    return m(0,0)
"""))
T.append(("rain2d", "Write Python function trap(height) that takes a 2D grid of non-negative integer heights and returns the total volume of rain water trapped (3D trapping rain water; water flows in 4 directions and drains off the border). Reply with one python code block only.",
"""assert trap([[1,4,3,1,3,2],[3,2,1,3,2,4],[2,3,3,2,3,1]])==4
assert trap([[3,3,3,3,3],[3,2,2,2,3],[3,2,1,2,3],[3,2,2,2,3],[3,3,3,3,3]])==10
assert trap([])==0
assert trap([[5]])==0
assert trap([[9,9,9],[9,0,9],[9,9,9]])==9
assert trap([[9,9,9],[9,0,9],[9,2,9]])==2
""", """
import heapq
def trap(h):
    if not h or not h[0]: return 0
    R,C=len(h),len(h[0]); q=[]; seen=set()
    for r in range(R):
        for c in range(C):
            if r in (0,R-1) or c in (0,C-1): heapq.heappush(q,(h[r][c],r,c)); seen.add((r,c))
    total=0
    while q:
        v,r,c=heapq.heappop(q)
        for a,b in ((r+1,c),(r-1,c),(r,c+1),(r,c-1)):
            if 0<=a<R and 0<=b<C and (a,b) not in seen:
                seen.add((a,b)); total+=max(0,v-h[a][b]); heapq.heappush(q,(max(v,h[a][b]),a,b))
    return total
"""))
T.append(("topo", "Write Python function order(n, edges): nodes 0..n-1, each edge (a, b) means a must come before b (duplicate edges may appear). Return the lexicographically smallest valid order as a list, or None if there is a cycle. Reply with one python code block only.",
"""assert order(4,[(3,1),(2,1)])==[0,2,3,1]
assert order(3,[(2,0)])==[1,2,0]
assert order(3,[(0,1),(1,2),(2,0)]) is None
assert order(0,[])==[]
assert order(3,[(1,0),(1,0)])==[1,0,2]
assert order(1,[(0,0)]) is None
assert order(5,[(4,0),(3,2)])==[1,3,2,4,0]
""", """
import heapq
def order(n,edges):
    g=[set() for _ in range(n)]
    for a,b in edges: g[a].add(b)
    d=[0]*n
    for a in range(n):
        for b in g[a]: d[b]+=1
    q=[i for i in range(n) if not d[i]]; heapq.heapify(q); out=[]
    while q:
        a=heapq.heappop(q); out.append(a)
        for b in g[a]:
            d[b]-=1
            if not d[b]: heapq.heappush(q,b)
    return out if len(out)==n else None
"""))
T.append(("window", "Write Python function min_window(s, t) returning the shortest substring of s that contains every character of t including duplicates; if several have the same length return the leftmost; return '' if none or if t is empty. Must run in linear time. Reply with one python code block only.",
"""assert min_window('ADOBECODEBANC','ABC')=='BANC'
assert min_window('a','aa')==''
assert min_window('aa','aa')=='aa'
assert min_window('abxxba','ab')=='ab'
assert min_window('abc','')==''
assert min_window('x'*200000+'yz','yz')=='yz'
assert min_window('bbaac','aba')=='baa'
""", """
from collections import Counter
def min_window(s,t):
    if not t: return ''
    need=Counter(t); miss=len(t); i=0; best=None
    for j,ch in enumerate(s):
        if need[ch]>0: miss-=1
        need[ch]-=1
        while not miss:
            if best is None or j-i+1<best[1]-best[0]: best=(i,j+1)
            need[s[i]]+=1
            if need[s[i]]>0: miss+=1
            i+=1
    return s[best[0]:best[1]] if best else ''
"""))
