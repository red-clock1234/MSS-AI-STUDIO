"""Render animation poses with the supplied PNG as the character texture."""
import sys,base64,math
from io import BytesIO
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base/"buildtools"))
import resvg_py
from PIL import Image
folder=base/"v33"/"icons"
texture=base64.b64encode((folder/"fox.png").read_bytes()).decode()
# The face and tail are fixed. Pivot each ear from its base, under the face.
body="""M392 409 Q422 351 475 340 Q511 331 549 340 Q601 351 631 409 Q644 442 663 450 Q666 453 649 470 Q665 472 654 482 Q630 511 590 529 Q612 577 614 625 Q648 648 642 693 Q662 678 652 633 C641 539 719 504 768 514 Q776 516 768 526 Q745 552 757 602 C797 746 681 773 616 746 Q636 773 616 776 Q595 779 569 774 L569 753 Q595 676 591 652 Q575 707 561 754 Q568 785 540 785 Q513 785 520 753 L525 708 L499 708 L504 753 Q511 785 484 785 Q456 785 463 754 Q447 689 433 652 Q432 689 455 754 L455 774 Q416 780 404 775 Q391 764 410 746 C369 705 374 653 410 625 Q410 582 434 529 Q390 506 366 478 Q363 472 375 470 Q353 451 363 449 Q381 442 392 409Z"""
ear="M392 409 C374 365 377 315 390 288 Q394 278 405 284 Q445 301 475 340 Q421 355 392 409Z"

def pose(blink,gaze=(0,0)):
    eyes=""
    if blink or gaze!=(0,0):
        for x,color,dx in [(455,"#00d4e3",6),(569,"#a10ef4",-6)]:
            eyes+=f'<circle cx="{x}" cy="462" r="25" fill="white"/>'
            if blink<.83:
                eyes+=f'<g transform="translate({x+gaze[0]},{462+gaze[1]}) scale(1,{1-blink})"><circle r="20" fill="{color}"/><circle cx="{dx}" cy="-6" r="5.4" fill="white"/></g>'
            else:eyes+=f'<path d="M{x-16} 464 q16 11 32 0" stroke="{color}" stroke-width="8" stroke-linecap="round" fill="none"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="460" height="540" viewBox="335 260 460 540">
    <defs><image id="art" width="1024" height="1024" xlink:href="data:image/png;base64,{texture}"/>
    <clipPath id="body"><path d="{body}"/></clipPath>
    <clipPath id="ears"><path d="{ear}"/><path d="{ear}" transform="translate(1024,0) scale(-1,1)"/></clipPath>
    </defs>
    <use xlink:href="#art" clip-path="url(#ears)"/><use xlink:href="#art" clip-path="url(#body)"/>{eyes}</svg>'''

# Keep the original gradient and line weight. Translate each row near the ear
# tip and ease the displacement to zero before it reaches the face.
def smoothstep(value):
    value=max(0,min(1,value))
    return value*value*(3-2*value)

def ear_frame(art,amount):
    width,height=art.size
    unit=height/540
    xs=[round(x*width/460) for x in (0,30,132,174,214,246,278,320,428,460)]
    ys=sorted({0,*[round(y*unit) for y in range(8,161,8)],height})

    def displaced(x,y):
        local=x/unit
        left=smoothstep((local-10)/20)*smoothstep((187-local)/55)
        right=smoothstep((local-254)/66)*smoothstep((452-local)/24)
        lift=smoothstep((157-y/unit)/116)
        return x+(left-.38*right)*amount*lift*unit,y

    return warp(art,xs,ys,displaced)

def warp(art,xs,ys,displaced):
    mesh=[]
    for top,bottom in zip(ys,ys[1:]):
        for left,right in zip(xs,xs[1:]):
            quad=(*displaced(left,top),*displaced(left,bottom),*displaced(right,bottom),*displaced(right,top))
            mesh.append(((left,top,right,bottom),quad))
    return art.transform(art.size,Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)

def gesture_frame(art,gesture,amount):
    width,height=art.size
    unit=height/540

    def displaced(px,py):
        x,y=px/unit,py/unit
        dx=dy=0
        if gesture=="tail":
            strength=smoothstep((x-282)/47)*smoothstep((448-y)/190)
            dx=amount*strength
            dy=-.42*dx
        elif gesture=="perk":
            left=smoothstep((x-14)/25)*smoothstep((186-x)/52)
            right=smoothstep((x-252)/52)*smoothstep((360-x)/30)
            dy=amount*max(left,right)*smoothstep((145-y)/111)
        else:
            strength=smoothstep((315-y)/75)
            if gesture=="nod":
                dy=amount*strength
            else:
                sine=math.sin(math.radians(amount))
                dx=-(y-220)*sine*strength
                dy=(x-176)*sine*strength
        return (x+dx)*unit,(y+dy)*unit

    xs=[*range(0,width,16),width]
    ys=[*range(0,height,16),height]
    return warp(art,xs,ys,displaced)

def render(blink,size,gaze=(0,0)):
    return resvg_py.svg_to_bytes(svg_string=pose(blink,gaze),height=size,skip_system_fonts=True)

art=Image.open(BytesIO(render(0,1080))).convert("RGBA")
for size in (92,144):
    # All click frames use the same rasterization as idle so the outline
    # never jumps between the resting pose and the first animated frame.
    idle=art.resize((round(art.width*size/1080),size),Image.Resampling.LANCZOS)
    idle.save(folder/f"fox-{size}-idle.png",optimize=True)
    for index,blink in enumerate((.28,.6,1)):
        Image.open(BytesIO(render(blink,1080))).resize(idle.size,Image.Resampling.LANCZOS).save(
            folder/f"fox-{size}-blink{index}.png",optimize=True)
    top=round(size*162/540)
    for index,amount in enumerate((-2,-5,-8,-9,2,3)):
        moved=ear_frame(art,amount).resize(idle.size,Image.Resampling.LANCZOS)
        frame=idle.copy()
        frame.paste(moved.crop((0,0,idle.width,top)),(0,0))
        frame.save(folder/f"fox-{size}-ear{index}.png",optimize=True)

for gesture,amounts in (("nod",(-4,-9,-14)),("tilt",(2,4,6)),
                        ("tail",(-7,-14,8,16)),("perk",(4,9,14))):
    for index,amount in enumerate(amounts):
        sprite=gesture_frame(art,gesture,amount)
        for size in (92,144):
            sprite.resize((round(art.width*size/1080),size),Image.Resampling.LANCZOS).save(
                folder/f"fox-{size}-{gesture}{index}.png",optimize=True)

for x in (-1,0,1):
    for y in (-1,0,1):
        if not (x or y):continue
        sprite=Image.open(BytesIO(render(0,1080,(5*x,4*y))))
        for size in (92,144):
            sprite.resize((round(art.width*size/1080),size),Image.Resampling.LANCZOS).save(
                folder/f"fox-{size}-gaze-{x+1}{y+1}.png",optimize=True)
