PRESETS={
 "cyberpunk":{"cyan":(255,240,20),"accent":(220,40,255),"density":1.0,"speed":1.0},
 "matrix":{"cyan":(60,255,80),"accent":(20,180,40),"density":.8,"speed":.8},
 "red_alert":{"cyan":(80,80,255),"accent":(20,20,220),"density":.9,"speed":1.25},
 "stealth":{"cyan":(170,150,110),"accent":(100,80,70),"density":.45,"speed":.55},
 "minimal":{"cyan":(240,240,240),"accent":(180,180,180),"density":.2,"speed":.35},
}
ORDER=tuple(PRESETS)

def cycle_preset(current):return ORDER[(ORDER.index(current)+1)%len(ORDER)] if current in ORDER else ORDER[0]
