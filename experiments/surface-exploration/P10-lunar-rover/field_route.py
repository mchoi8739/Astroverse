"""Audit the site, closed-container transport and mobility evidence against mission.md."""
import hashlib
import json
import math

import numpy as np
from collect import HZ,STEPS
from field_hill import metrics
from field_site import SEEDS,weigh,STROKE,material
from regolith import BIN_X,RIM
from field_transit import MARKS,LANDER_X,LANDER_R,ENVELOPE
from sortie import ROOT,SITES,save
from survey_report import write
import sizing as spec


def require(condition,message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def bin_check(site,s):
    require(site==s["site"] and s["seed"]==SEEDS[SITES.index(site)],"Wrong site")
    known,inside = set(s["verified"]),set(s["retained"])
    require(known<=inside and len(inside)==len(s["retained"]) and
            len(known)==len(s["verified"]),"Unaccounted sample")
    for ids,key in ((known,"traced_g"),(inside,"physical_g")):
        grams = weigh(ids,s["mass_kg"])
        require(all(g>0 for g in grams) and np.allclose(grams,s[key],rtol=0,atol=1.e-6),
                "Inconsistent manifest")
    require(s["lock_ticks"]==360 and 0<=s["lock_error_m"]<=.0005,"Closure")
    require(sum(s["physical_g"])<=1000/3,"Bin over limit")
    require(s["physical_g"][0]>=200 and s["physical_g"][1]>=50,"Sample below target")


def mobility(h):
    require(h["lost_ticks"]==0 and h["stow_error_deg"]<1 and h["max_cross_m"]<.05 and
            h["rollback_m"]<.005 and h["drift_m"]<.005,"Unstable loaded traverse")
    for phase,sign in (("up",1),("down",-1)):
        part = h[phase]
        require(abs(sign*part["speed_m_s"]-.2)<=.01 and abs(part["slip"])<.02 and
                0<h["brake_"+phase+"_m"]<.5 and 4.7<part["metre_s"]<5.3,"Drive response")


def budget(travel_s,work_s,handling_s,capacity=None):
    if capacity is None:
        capacity = spec.CELLS_SERIES*spec.battery()[2]*spec.CELL_WH*spec.USABLE
    duration = travel_s+work_s+handling_s
    used = (sum(spec.BASE_W.values())*duration+spec.DRIVE_W*travel_s+spec.ARM_W*work_s)/3600
    require(travel_s<=1800 and work_s<=2700 and handling_s<=2700 and duration<=7200,
            "Time allocation exceeded")
    require(1.2*used<=capacity,"Insufficient return margin")
    return dict(duration_s=duration,travel_s=travel_s,sampling_s=work_s,inspection_s=handling_s,
                usable_Wh=capacity,planned_Wh=used,reserved_Wh=.2*used,
                remaining_Wh=capacity-used,after_reserve_Wh=capacity-1.2*used)


def overlap_offset(centres):
    """Distance outside the original Talon centre envelope in tool coordinates."""
    nearest = np.clip(centres,[.031,-.054,-.021],[.100,.054,.026])
    return np.linalg.norm(centres-nearest,axis=-1)


def passage(s,data):
    """Independent check using only recorded poses. Never change the historical score."""
    t = data["ticks"]
    xyz = data["frames"][:,:,:3].astype(float)
    bodies = data["motion"][np.minimum(t//6,len(data["motion"]))-1]
    def local(index):
        m = bodies[:,index]
        return (xyz-m[:,None,3,:3])@m[:,:3,:3].transpose(0,2,1)
    base,tool = local(0),local(2)
    offsets = overlap_offset(tool)
    ids = data["grains"].tolist()
    samples = list(material(s["seed"]))
    rows = []
    def window(label,end):
        j = next(i for i,p in enumerate(STEPS) if p[0]==label)
        start = end-sum(round(q[1]*HZ) for q in STEPS[j:])
        return (t>start)&(t<=start+round(STEPS[j][1]*HZ))
    for key in s["retained"]:
        j = ids.index(key)
        _,_,_,r,dims,_ = samples[int(key[4:])]
        radius = min(dims)/2 if dims else r
        require(xyz[0,j,2]<.29,"Sample already elevated")
        events = []
        for q in s["passes"]:
            e = q["end_tick"]
            lift = np.flatnonzero(window("LIFT",e)&(xyz[:,j,2]>.29)&(offsets[:,j]<radius))
            above = np.flatnonzero(window("POUR",e)&(base[:,j,2]+.42>RIM)&
                                   (abs(base[:,j,0]-BIN_X)<.100)&(abs(base[:,j,1])<.100))
            if len(lift)>=2 and len(above) and t[lift[-1]]<t[above[0]]:
                events.append((q["attempt"],lift,above))
        require(events,"No separate lift and mouth observations for "+key)
        attempt,lift,above = events[-1]
        a,b = lift[-1],above[0]
        rows.append(dict(site=s["site"],id=key,grams=1000*s["mass_kg"][key],
                         strict=int(key in s["verified"]),events=len(events),last_attempt=attempt,
                         lift_tick=t[a],lift_samples=len(lift),centre_hits=int(sum(offsets[lift,j]==0)),
                         tip_x_mm=tool[a,j,0]*1000,tip_z_mm=tool[a,j,2]*1000,
                         offset_mm=offsets[a,j]*1000,radius_mm=radius*1000,
                         mouth_tick=t[b],mouth_samples=len(above),
                         height_above_rim_mm=(base[b,j,2]+.42-RIM)*1000))
    return rows


def audit(folder):
    from drive_energy import signals
    legs = read(folder/"transit.json")
    require(len(legs)==4,"Missing leg")
    sites,route,inventory = [],[],[]
    start = distance = mass = travel = work = handling = traced = 0.
    manifest = set()
    for i,leg in enumerate(legs):
        data = np.load(folder/f"leg{i}.npz")["trace"]
        t,x,y,v = data.T
        require(np.isfinite(data).all() and len(data)==leg["steps"] and
                np.allclose(t*HZ,np.arange(1,len(t)+1)) and leg["index"]==i and
                start==leg["start_m"] and x[-1]==leg["end_m"] and
                leg["unsupported"]==0 and leg["longest_gap"]==0 and
                abs(x[-1]-MARKS[i])<.025 and max(abs(y))<.05 and max(x)<=100 and
                min(x)-ENVELOPE>LANDER_X+LANDER_R and max(abs(v[-360:]))<.0001,
                "Route or handoff")
        require(leg["ids"]==sorted(manifest) and abs(leg["grams"]-mass)<1.e-5 and
                (not manifest or leg["checks"]>=len(t)//60) and leg["max_error_m"]<=.0005,
                "Sealed cargo mismatch")
        moving = np.flatnonzero(abs(v)>=.19999)
        speed = abs(x[moving[-1]]-x[moving[0]])/(t[moving[-1]]-t[moving[0]])
        require(abs(speed-.2)<.01,"Transit speed")
        for j in range(0,len(t),60):
            route.append(dict(seconds=travel+work+handling+t[j],segment=f"Leg {i+1}",
                              position_m=x[j],cargo_g=mass))
        travel += t[-1]
        distance += abs(start-x[0])+abs(np.diff(x)).sum()
        if i==3:
            break
        site = SITES[i]
        p = folder/site/"talon"
        s = read(p/"station.json")
        bin_check(site,s)
        require(hashlib.sha256((p/"Regolith_check.usda").read_bytes()).hexdigest()==s["scene"],
                "Wrong scene")
        a = np.load(p/"measurements.npz")
        n = s["steps"]
        require(len(a["motion"])==n//6 and a["ticks"][0]==180 and a["ticks"][-1]==n
                and len(a["frames"])==len(a["ticks"]) and np.isfinite(a["frames"]).all(),
                "Incomplete observation")
        inventory.extend(passage(s,a))
        require(len(a["lid"])==600 and max(abs(a["lid"][-360:]-STROKE))<=.0005 and
                s["mechanism"]["steps"]==n and s["mechanism"]["min_fork_mm"]>=5 and
                all(q["wrist"]["min_gap_mm"]>=5 for q in s["passes"]),"Clearance or lid")
        forces = a["forces"]
        drives = a["drives"]
        require(len(forces)==n==len(drives) and np.isfinite(forces).all() and
                max(forces)==s["peak_N"],"Incomplete load record")
        overloads = set(np.flatnonzero(forces>15)+1)
        for stop in s["stops"]:
            first,last = stop["tick"],stop["exit_tick"]
            require(first in overloads and last-first==480 and
                    (drives[first:last,0]==0).all() and max(forces[last-HZ:last])<=1.,
                    "Incomplete recovery")
            overloads.difference_update(range(first,last+1))
        require(not overloads,"Unhandled overload")
        watts = signals("talon",drives)[2]
        require(abs(watts.sum()/HZ-s["motor_J"])<1.e-5,"Power trace")
        start = x[-1]+s["final_x_m"]
        track = a["motion"][:,0,3,0]
        distance += abs(np.diff(np.r_[0.,track,s["final_x_m"]])).sum()
        handling += 60.
        for j in range(0,len(track),10):
            route.append(dict(seconds=travel+work+handling+(j+1)/20,segment="Site "+site,
                              position_m=x[-1]+track[j],cargo_g=mass))
        work += n/HZ
        handling += 60.
        mass += sum(s["physical_g"])
        traced += sum(s["traced_g"])
        manifest.update(site+"_"+k for k in s["retained"])
        sites.append(dict(site=site,seed=s["seed"],passes=len(s["passes"]),stops=len(s["stops"]),
                          soil_g=s["physical_g"][0],rock_g=s["physical_g"][1],loaded_g=sum(s["physical_g"]),
                          traced_soil_g=s["traced_g"][0],traced_rock_g=s["traced_g"][1],
                          body_count=len(s["retained"]),time_s=n/HZ,motor_J=s["motor_J"],
                          peak_N=s["peak_N"],lock_error_mm=s["lock_error_m"]*1000))
    handling += 60.
    require(distance<=240 and traced<=mass+1.e-6 and 750<=mass<=1000,"Distance or mass")
    miss = math.hypot(x[-1],y[-1])
    require(miss<=1.,"Handoff out of range")
    hill = {}
    for key,grade in (("level",0),("grade",10)):
        h = read(folder/(key+".json"))
        calculated = metrics(np.load(folder/(key+".npy")))
        require(h["grade_deg"]==grade and h["ballast_kg"]==1. and
                all(h[k]==value for k,value in calculated.items()),"Wrong slope or load")
        mobility(h)
        hill[key] = h
    result = dict(sites=sites,driven_m=distance,furthest_m=max(r["position_m"] for r in route),
                  retained_g=mass,traced_g=traced,handoff_m=miss,loaded_bodies=len(manifest),
                  clearance_m=min(r["clearance_m"] for r in legs),hill=hill,
                  **budget(travel,work,handling))
    write("manifest.csv",sites,root=folder)
    write("passage.csv",inventory,root=folder)
    write("track.csv",route,root=folder)
    save(folder/"mission.json",result)
    print("ROUTE_OK",folder.name,{k:v for k,v in result.items() if k not in ("sites","hill")})
    return result


def report(version,check=False):
    from field_trials import analyze
    from field_feedback import BEGIN,END
    result = audit(ROOT/version)
    if not check:
        return
    require(result==audit(ROOT/("replay" if version=="primary" else "primary")),"Run mismatch")
    for file in ["transit.json","level.npy","grade.npy",*[f"{s}/talon/station.json" for s in SITES]]:
        require((ROOT/"primary"/file).read_bytes()==(ROOT/"replay"/file).read_bytes(),file)
    for file in [*(f"leg{i}.npz" for i in range(4)),*(f"{s}/talon/measurements.npz" for s in SITES)]:
        with np.load(ROOT/"primary"/file) as left, np.load(ROOT/"replay"/file) as right:
            require(left.files==right.files and all(np.array_equal(left[k],right[k]) for k in left),
                    "Nonrepeatable trace "+file)
    require(len(analyze())==84,"Factor evidence")
    feedback = read(ROOT/"feedback.json")
    require(feedback["prescribed"]["peak_offset_mm"]==0 and
            feedback["compliant"]["peak_offset_mm"]>0,"No reaction feedback")
    for mode in feedback:
        data = np.loadtxt(ROOT/(mode+".csv"),delimiter=",",skiprows=1)
        require(len(data)==END-BEGIN and np.isfinite(data).all() and max(data[:,4])<=15,
                "Incomplete GPU trace")
    images = read(ROOT/"images.json")
    photos = set()
    for s in SITES:
        n = read(ROOT/version/s/"talon"/"station.json")["steps"]
        for key,tick in (("before",180),("after",n)):
            photo = ROOT/f"{s}-{key}.png"
            shot = images[photo.stem]
            raw = photo.read_bytes()
            require(raw.startswith(b"\x89PNG\r\n\x1a\n") and len(raw)>10000 and
                    shot["tick"]==tick and shot["site"]==s,"Invalid photograph")
            photos.add(hashlib.sha256(raw).hexdigest())
    require(len(photos)==6,"Duplicate photographs")
    print("MISSION_OK",flush=True)
