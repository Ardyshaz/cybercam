import cv2, math
CYAN=(255,240,20);MAGENTA=(220,40,255);PURPLE=(255,60,170);WHITE=(240,240,240);DARK=(20,8,25)

def corners(frame,box,color=CYAN,length=18,thickness=2):
    x1,y1,x2,y2=map(int,box)
    for x,sx in ((x1,1),(x2,-1)):
        for y,sy in ((y1,1),(y2,-1)):
            cv2.line(frame,(x,y),(x+sx*length,y),color,thickness,cv2.LINE_AA);cv2.line(frame,(x,y),(x,y+sy*length),color,thickness,cv2.LINE_AA)

def label(frame,text,origin,color=CYAN,scale=.45):
    x,y=map(int,origin);(w,h),_=cv2.getTextSize(text,cv2.FONT_HERSHEY_SIMPLEX,scale,1)
    cv2.rectangle(frame,(x-4,y-h-6),(x+w+5,y+5),DARK,-1);cv2.putText(frame,text,(x,y),cv2.FONT_HERSHEY_SIMPLEX,scale,color,1,cv2.LINE_AA)

def ring(frame,center,radius,phase,color=CYAN):
    for start in range(0,360,90):cv2.ellipse(frame,tuple(map(int,center)),(int(radius),int(radius)),0,start+phase,start+phase+55,color,2,cv2.LINE_AA)
