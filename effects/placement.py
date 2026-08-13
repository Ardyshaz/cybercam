"""Collision-aware HUD callout placement."""
from __future__ import annotations

OFFSETS=((0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1))

def overlap(a,b):
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))

def clip_box(box,width,height):
    x1,y1,x2,y2=box;return (max(0,x1),max(0,y1),min(width,x2),min(height,y2))

def place_callout(anchor,size,frame_size,obstacles=(),previous=None,gap=18):
    ax1,ay1,ax2,ay2=anchor;w,h=size;fw,fh=frame_size;cx=(ax1+ax2)/2;cy=(ay1+ay2)/2
    candidates=[]
    for dx,dy in OFFSETS:
        x=cx-w/2+dx*((ax2-ax1)/2+w/2+gap);y=cy-h/2+dy*((ay2-ay1)/2+h/2+gap)
        box=(x,y,x+w,y+h);clipped=clip_box(box,fw,fh)
        clipped_area=w*h-max(0,clipped[2]-clipped[0])*max(0,clipped[3]-clipped[1])
        score=clipped_area*10+sum(overlap(box,o)*5 for o in obstacles)+overlap(box,anchor)*20
        if previous:score+=((x-previous[0])**2+(y-previous[1])**2)**.5*.15
        candidates.append((score,box))
    return min(candidates,key=lambda item:item[0])[1]

def boundary_point(box,target):
    x1,y1,x2,y2=box;cx=(x1+x2)/2;cy=(y1+y2)/2;tx,ty=target;dx,dy=tx-cx,ty-cy
    if dx==dy==0:return (cx,cy)
    scale=min((x2-x1)/2/abs(dx) if dx else 1e9,(y2-y1)/2/abs(dy) if dy else 1e9)
    return (cx+dx*scale,cy+dy*scale)
