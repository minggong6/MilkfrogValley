"""Offline articulated GLB -> 8-frame RGBA strips. Run from the repo root.
Requires Python with numpy and Pillow and a C++17 compiler. Ships no native code in the game.
"""
import ctypes
import io
import json
import math
from pathlib import Path
import struct
import subprocess
import tempfile
import numpy as np
from PIL import Image, ImageFilter

ART = Path(__file__).resolve().parents[1] / "src" / "art"
MODES = ("wave","belly","dance","shock","dab","sleep","heart","squat","spin",
         "walk_down","walk_up","walk_left","walk_right")


def read_model(name):
    data = (ART / name / (name+".glb")).read_bytes()
    length, = struct.unpack_from("<I",data,12)
    doc = json.loads(data[20:20+length])

    def view(i):
        v = doc["bufferViews"][i]
        start = 28+length+v.get("byteOffset",0)
        return data[start:start+v["byteLength"]]

    def array(i):
        a = doc["accessors"][i]
        dtype = {5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]]
        return np.frombuffer(view(a["bufferView"]),dtype=dtype).reshape(a["count"],-1)

    image = Image.open(io.BytesIO(view(doc["images"][0]["bufferView"]))).convert("RGB")
    texture = np.asarray(image).copy()
    coords, normals, uvs, triangles = [], [], [], []
    count=0
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            attrs=prim["attributes"]
            pos=array(attrs["POSITION"])
            coords.append(pos)
            normals.append(array(attrs["NORMAL"]))
            if "TEXCOORD_0" in attrs:
                uv=array(attrs["TEXCOORD_0"])
            else:
                m=prim["material"]
                rgb=doc["materials"][m]["pbrMetallicRoughness"]["baseColorFactor"][:3]
                texture[0,m]=np.power(rgb,1/2.2)*255
                uv=np.tile([(m+.5)/image.width,.5/image.height],(len(pos),1))
            uvs.append(uv)
            triangles.append(array(prim["indices"]).astype(np.int32).reshape(-1,3)+count)
            count+=len(pos)
    xyz=np.vstack(coords)
    return xyz/xyz[:,1].max(),np.vstack(normals),np.vstack(uvs).astype("f"),np.vstack(triangles),texture


def smooth(a,b,x):
    v=np.clip((x-a)/(b-a),0,1)
    return v*v*(3-2*v)


def split_mesh(xyz,norm,uv,faces,pink):
    # The sculpt is a single surface. Cut each sleeve below its shoulder
    # at the inside seam and tuck both cut edges into the torso.
    x,y,z=xyz.T
    height=[.30,.35,.39,.45,.51,.56,.62,.68,.74,.79]
    seam=np.interp(y,height,[.18,.188,.202,.219,.226,.219,.20,.178,.15,.138])
    if pink:
        seam+=.004
    arm=(abs(x)>seam)&(y>.295)&(y<.79)
    w=np.where(arm,smooth(.78,.614,y),0)
    bad=np.ptp(w[faces],axis=1)>.35
    upper=np.where(arm,smooth(.785,.61,y),0)
    return xyz,norm,uv,faces[~bad],upper


def render(name, raster, modes=MODES):
    xyz,norm,uv,faces,tex=read_model(name)
    x,y,z=xyz.T
    sign=np.sign(x)
    whole=faces
    xyz,norm,uv,cut,weights=split_mesh(xyz,norm,uv,faces,name=='pink')
    leg=smooth(.31,.048,y)
    upper=smooth(.28,.86,y)
    pink=name=="pink"
    print(name, "arm fraction",round(float(weights.mean()),3),flush=True)
    for mode in modes:
        if mode.startswith("walk") or mode=="spin":
            faces=whole
            arm=smooth(.16,.25,abs(x))*smooth(.79,.58,y)*smooth(.30,.36,y)
        else:
            faces=cut
            arm=weights
        sheet=Image.new("RGBA",(192*8,192))
        for frame in range(8):
            phase=math.tau*frame/8
            swing=math.sin(phase)
            bounce=abs(swing)
            X,Y,Z=x.copy(),y.copy(),z.copy()
            yaw=tilt=bend=drop=lift=0
            stride=spread=0
            raise_arm=forward=elbow=cross=0
            if mode.startswith("walk"):
                yaw={"down":0,"up":math.pi,"right":math.pi/2,"left":-math.pi/2}[mode[5:]]
                stride=.08*swing
                lift=.018*bounce
                forward=-sign*swing*.24
                tilt=swing*.035
            elif mode=="spin":
                yaw=phase
                raise_arm=0
                drop=.04*bounce
            elif mode=="wave":
                raise_arm=np.where(sign>0,1.10,.04)
                elbow=np.where(sign>0,1.47+.46*swing,0)
                forward=np.where(sign<0,.42,0)
                spread=.09
                drop=.08+.025*swing
                tilt=-.08
            elif mode in ("belly","heart"):
                forward=.65 if mode=="belly" else 1.05
                elbow=-.97 if mode=="belly" else -1.10
                cross=.055
                drop=.032*bounce
                tilt=.075*swing
            elif mode=="shock":
                raise_arm=1.12
                elbow=1.58+.16*swing
                lift=.046*bounce
                spread=.06
            elif mode=="dance":
                tilt=.20*swing
                raise_arm=.48+sign*.47*swing
                elbow=.62+sign*.53*swing
                drop=.08*bounce
                spread=.088
                yaw=.3*swing
            elif mode=="dab":
                tilt=-.32+.04*swing
                raise_arm=np.where(sign>0,1.58,.96)
                elbow=np.where(sign>0,.35,1.66)
                forward=np.where(sign<0,.65,.03)
                drop=.08
                spread=.08
            elif mode=="squat":
                drop=.075+.048*swing
                spread=.13
                forward=.75
                raise_arm=.22
            elif mode=="sleep":
                drop=.105+.012*swing
                bend=.43
                forward=.60
                elbow=-.8
                spread=.095
            # Local elbow and shoulder rotations, followed by a vertical spine lean.
            ax=abs(x)
            ay=y
            az=z
            angle=elbow*smooth(.56,.455,y)
            ax,ay=(.26+(ax-.26)*np.cos(angle)-(ay-.505)*np.sin(angle),
                   .505+(ax-.26)*np.sin(angle)+(ay-.505)*np.cos(angle))
            co,si=np.cos(raise_arm),np.sin(raise_arm)
            ax,ay=(.176+(ax-.176)*co-(ay-.68)*si,
                   .68+(ax-.176)*si+(ay-.68)*co)
            co,si=np.cos(forward),np.sin(forward)
            az,ay=((az-.025)*co-(ay-.68)*si+.025,
                   .68+(ay-.68)*co+(az-.025)*si)
            if mode=="dab":
                # The bent arm crosses the chin; bring the elbow in front of
                # the chest to avoid intersecting the belly as the torso leans.
                fold=smooth(.56,.36,y)
                ax=np.where(sign<0,ax-.27*fold,ax)
                ay=np.where(sign<0,ay+.026*fold,ay)
                az=np.where(sign<0,az+.18*smooth(.69,.46,y),az)
            X+=arm*(sign*(ax-cross*smooth(.53,.37,y))-x)
            Y+=arm*(ay-y)
            Z+=arm*(az-z)
            Z+=sign*leg*stride
            X+=sign*leg*spread + sign*drop*.35*np.exp(-((y-.16)/.055)**2)
            Y+=leg*np.maximum(0,sign*stride)*.35
            Y+=lift-drop*np.maximum(arm,smooth(0,.4,y))
            X+=tilt*upper*(Y-.27)
            Z+=bend*upper*(Y-.32)
            if mode in ('belly','heart','sleep'):
                Z+=arm*.04
            if bend:
                Y-=.12*upper**3
            co,si=math.cos(yaw),math.sin(yaw)
            X,Z=X*co+Z*si,Z*co-X*si
            light=np.ones_like(x)
            if pink:
                nx,ny,nz=norm.T
                light=.81+.24*np.clip(ny*.65+nz*.72-nx*.3,-.5,1)+.07*ny
            size=576
            points=np.stack(((96+158*X)*3,(184-158*Y)*3,Z,light),axis=1).astype("f")
            buf=np.zeros((size,size,4),np.uint8)
            ptr=lambda a:ctypes.c_void_p(a.ctypes.data)
            raster(len(x),len(faces),ptr(points),ptr(uv),ptr(faces),ptr(tex),
                   tex.shape[1],tex.shape[0],size,ptr(buf))
            im=Image.fromarray(buf)
            if mode != "spin" and not mode.startswith("walk"):
                # On the oversampled silhouette, clear stray slivers narrower than
                # two output pixels before downsampling. Preserve source shading.
                mask=im.getchannel("A")
                upper_body=(0,0,size,int(.78*size))
                coverage=mask.crop(upper_body)
                coverage=coverage.filter(ImageFilter.MinFilter(7)).filter(ImageFilter.MaxFilter(7))
                mask.paste(coverage, upper_body)
                im.putalpha(mask)
            im=im.resize((192,192),Image.Resampling.LANCZOS)
            sheet.paste(im,(frame*192,0))
        sheet.save(ART/name/(mode+".png"))
        print(name,mode,flush=True)


if __name__=="__main__":
    import sys
    with tempfile.TemporaryDirectory() as folder:
        lib=Path(folder)/"raster.so"
        subprocess.run(["c++","-std=c++17","-O3","-shared","-fPIC",str(Path(__file__).with_name("valley_raster.cpp")),"-o",str(lib)],check=True)
        raster=ctypes.CDLL(str(lib)).draw
        raster.restype=None
        for name in ("frog","pink"):
            render(name,raster,sys.argv[1:] or MODES)
