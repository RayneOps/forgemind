"""Conservative rectangular envelopes and Manhattan route rules, no inferred copper."""
from itertools import combinations
from .layout import Place, Layout, Track
from .assembly import Assembly, PARTS


def derive(a: Assembly) -> Layout:
    b=a.board
    if not b:
        raise ValueError("Add a board outline first")
    layout=(a.layout or Layout()).model_copy(deep=True)
    prior={p.ref:p for p in layout.places}
    if len(prior)!=len(layout.places):
        raise ValueError("Duplicate placement")
    from math import ceil,sqrt
    count=max(1,len(a.parts))
    cols=max(1,min(int((b.length-2)//12),ceil(sqrt(count))))
    rows=ceil(count/cols)
    dx,dy=max(12,b.length/cols),max(10,b.width/rows)
    # New positions only. Keep saved coordinates even across outline edits.
    layout.places=[prior.get(p.ref) or Place(ref=p.ref,x=round((i%cols+.5)*dx*2)/2,
                    y=round((i//cols+.5)*dy*2)/2) for i,p in enumerate(a.parts)]
    return layout


def rectangle(x,y,u,v,r):
    return (min(x,u)-r,min(y,v)-r,max(x,u)+r,max(y,v)+r)


def near(a,b,gap):
    return max(a[0]-b[2],b[0]-a[2],a[1]-b[3],b[1]-a[3])<gap-1e-9


def inspect_board(a: Assembly, auto: bool=False) -> dict:
    layout=derive(a)
    b,e=a.board,a.enclosure
    errors=[]
    pads={}
    bodies=[]
    nets={p.pin:p.net for p in a.pins}
    copper=[]
    keep=[rectangle(*r,0) for r in layout.keepouts]
    f=e.features
    if f and f.pitch:
        if f.pitch+4>b.length or b.width<4:
            errors.append("Mounting apertures outside board")
        for sign in (-1,1):
            x=(b.length+sign*f.pitch)/2
            keep.append(rectangle(x,b.width/2,x,b.width/2,1.5))
    def inside(r):
        return min(r[0],r[1],b.length-r[2],b.width-r[3])>=layout.gap and not any(near(r,k,layout.gap) for k in keep)
    for part,pos in zip(a.parts,layout.places,strict=True):
        dx,dy=[(1,0),(0,1),(-1,0),(0,-1)][pos.angle//90]
        w,h=(4,2) if dx else (2,4)
        body=(pos.x-w,pos.y-h,pos.x+w,pos.y+h)
        if not inside(body):
            errors.append(pos.ref+" edge or keepout")
        for ref,r in bodies:
            if near(body,r,layout.gap):
                errors.append(pos.ref+" overlaps "+ref)
        bodies.append((pos.ref,body))
        terminals=PARTS[part.kind][1]
        for i,t in enumerate(terminals):
            pin=part.ref+"."+t
            dist=0 if len(terminals)==1 else (-2.5 if i==0 else 2.5)
            x,y=pos.x+dist*dx,pos.y+dist*dy
            pads[pin]=[x,y]
            if pin not in nets:
                errors.append("Missing net "+pin)
            copper.append((nets.get(pin),rectangle(x,y,x,y,.6)))
    for (net,r),(other,s) in combinations(copper,2):
        if net!=other and near(r,s,layout.gap):
            errors.append("Pad clearance violation")
    parent={k:k for k in pads}
    def root(p):
        while parent[p]!=p:
            p=parent[p]
        return p
    segments=[]
    def route(t):
        net=nets.get(t.start)
        if not net or net!=nets.get(t.end) or t.start==t.end:
            return False
        x,y=pads[t.start]
        u,v=pads[t.end]
        m,n=(u,y) if t.bend=="horizontal" else (x,v)
        lines=[s for s in [(x,y,m,n),(m,n,u,v)] if s[:2]!=s[2:]]
        boxes=[rectangle(*s,.125) for s in lines]
        if not lines or any(not inside(r) or any(other!=net and near(r,bx,layout.gap) for other,bx in copper) for r in boxes):
            return False
        segments.extend([dict(net=net,points=s) for s in lines])
        copper.extend((net,r) for r in boxes)
        parent[root(t.start)]=root(t.end)
        return True
    for t in layout.tracks:
        if not route(t):
            errors.append("Invalid or conflicting copper "+t.start+" → "+t.end)
    if auto:
        for p,q in combinations(pads,2):
            if len(layout.tracks)>=96:
                break
            if nets.get(p)==nets.get(q) and root(p)!=root(q):
                for bend in ("horizontal","vertical"):
                    t=Track(start=p,end=q,bend=bend)
                    if route(t):
                        layout.tracks.append(t)
                        break
    air=[]
    for net in sorted(set(nets.values())):
        members=list(dict.fromkeys(root(p) for p in pads if nets.get(p)==net))
        air.extend([[members[0],p] for p in members[1:]])
    above=e.height-e.floor-layout.thickness-4
    if above<0 or layout.thickness+4>b.height:
        errors.append("Component stack exceeds height envelope")
    access=[]
    for p,pos in zip(a.parts,layout.places):
        if p.kind=="connector":
            aligned=bool(f and f.opening and pos.angle==0 and abs(pos.x-b.length/2)+4<=f.opening/2
                         and pos.y<=4 and 1<=layout.thickness<=3)
            access.append([p.ref,aligned])
            if not aligned:
                errors.append(p.ref+" front opening not aligned")
    return dict(layout=layout.model_dump(),pads=pads,segments=segments,air=air,errors=errors,
                origin="top left, +y down, mm",layers=["F.Cu","B.Cu"],stack_gap_mm=above,
                access=access,cable_space="unknown",footprints="synthetic 8 × 4 × 4 mm, pitch 5 mm",
                verdict="fail" if errors or air else "pass",fabrication="blocked · no verified physical footprints")
