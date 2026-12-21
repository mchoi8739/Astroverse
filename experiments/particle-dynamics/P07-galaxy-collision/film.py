"""Render optically thin stellar light with a synthetic camera and PSF."""
import os
import shutil
import subprocess

import numpy as np
import warp as wp

from dynamics import DURATION, NB, ND, norm
from tracers import COUNT, LIVE

W, H, FPS = 1920, 1080, 30
RGB = wp.array2d(dtype=wp.vec3)


@wp.kernel
def splat(pos: wp.array(dtype=wp.vec3), colors: wp.array(dtype=wp.vec3),
          right: wp.vec3, up: wp.vec3, gain: float, image: RGB):
    i = wp.tid()
    u = wp.dot(pos[i], right) + 960.0
    v = 540.0 - wp.dot(pos[i], up)
    x = int(wp.floor(u))
    y = int(wp.floor(v))
    color = colors[i] * gain
    if x >= 2 and x < 1918 and y >= 2 and y < 1078:
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                rx = float(x+dx) - u
                ry = float(y+dy) - v
                wp.atomic_add(image, y+dy, x+dx, color*wp.exp(-1.35*(rx*rx+ry*ry)))


@wp.kernel
def smooth(src: RGB, dy: int, dx: int, dst: RGB):
    y, x = wp.tid()
    total = wp.vec3(0.)
    for j in range(-6, 7):
        yy = wp.clamp(y+j*dy, 0, 1079)
        xx = wp.clamp(x+j*dx, 0, 1919)
        total += src[yy, xx] * wp.exp(-0.08*float(j*j))
    dst[y, x] = total * 0.16137


@wp.kernel
def finish(stars: RGB, soft: RGB, glow: RGB, halo: RGB, sky: RGB,
           dst: wp.array3d(dtype=wp.uint8)):
    y, x = wp.tid()
    d = wp.vec2(float(x)/960.0-1., float(y)/540.0-1.)
    shade = 1.0 - 0.15*wp.dot(d, d)
    rgb = (stars[y,x]*0.13 + soft[y,x]*0.43 + glow[y,x]*0.36 + halo[y,x]*0.19)
    rgb = (rgb + sky[y,x]) * shade
    for j in range(3):
        value = rgb[j]
        out = 255.0 * wp.pow(value/(1.0+value), 0.54)
        dst[y, x, j] = wp.uint8(wp.clamp(out + 0.5, 0., 255.))


def background(rng):
    """Fixed, synthetic field stars. No background objects enter the solver."""
    sky = np.zeros((H, W, 3), np.float32)
    sky[:] = [0.00036, 0.00064, 0.00164]
    yy, xx = np.mgrid[-14:15, -14:15]
    r2 = xx*xx + yy*yy
    for x, y in rng.integers([14, 14], [W-14, H-14], size=(4200, 2)):
        f = 0.0018 * min(1/(rng.random()+0.001)**1.18, 3200.)
        color = np.array([1., 0.78, 0.56] if rng.random()<0.24 else [0.58, 0.76, 1.])
        psf = np.exp(-r2/(0.52+min(f, 1))) + 0.026*np.exp(-r2/15) + 0.003*np.exp(-r2/75)
        if f > 1.:
            psf += 0.037*np.exp(-np.minimum(xx*xx, yy*yy)*3-r2/44)
        sky[y-14:y+15, x-14:x+15] += (f*psf)[:,:,None]*color
    return sky


def camera(t):
    """A continuous dolly in orthographic projection, widening to follow the debris."""
    def ease(a, b):
        x = np.clip((t-a)/(b-a), 0., 1.)
        return x*x*(3-2*x)
    width = 138 - 46*ease(0, 290) + 0.39*np.logaddexp(0, (t-389)/38)*38
    angle = np.radians(-11 + 13*ease(0, 230) - 14*ease(230, 350) + 47*ease(350, 850))
    tilt = np.radians(47 - 18*ease(0, 305) + 26*ease(320, 610) - 19*ease(700, 1200))
    c, s = np.cos(angle), np.sin(angle)
    a, b = np.cos(tilt), np.sin(tilt)
    return width, np.array([c,s,0.]), np.array([-s*a,c*a,b])


def light(stars, live):
    rng = np.random.default_rng(707)
    centers = np.median(live[0].reshape(2, LIVE, 3)[:, ND:ND+NB], axis=1)
    r = norm(stars[0].reshape(2, COUNT, 3)-centers[:,None,:]).reshape(-1, 1)
    cold = np.clip((r-1.)/8 + rng.normal(0, 0.26, r.shape), 0, 1)
    blue, gold = np.array([0.25, 0.50, 1.43]), np.array([1.53, 0.73, 0.26])
    brightness = np.minimum(rng.lognormal(-0.9, 1.35, r.shape), 65.)
    disk = brightness * ((1.-cold)*gold + cold*blue)
    bulge = np.tile([6., 3.6, 1.8], (2*NB, 1))
    return np.vstack([disk, bulge])


class Exposure:
    """Common point spread function and camera for both P07 experiments."""
    def __init__(self, colors, device):
        self.device = device
        self.sky = wp.array(background(np.random.default_rng(730)), dtype=wp.vec3, device=device)
        self.colors = wp.array(colors, dtype=wp.vec3, device=device)
        self.pos = wp.empty_like(self.colors)
        self.layers = [wp.empty((H, W), dtype=wp.vec3, device=device) for _ in range(5)]
        self.frame = wp.empty((H, W, 3), dtype=wp.uint8, device=device)

    def project(self, width, right, up):
        scale = W / width
        sharp, fine, diffuse, halo, temp = self.layers
        sharp.zero_()
        gain = 0.21 * (scale/16)**0.88
        wp.launch(splat, len(self.pos), [self.pos, self.colors, wp.vec3(*(scale*right)),
                  wp.vec3(*(scale*up)), gain, sharp], device=self.device)
        for src, dst, stride in ((sharp, fine, 1), (fine, diffuse, 4), (diffuse, halo, 4*4)):
            wp.launch(smooth, (H, W), [src, 0, stride, temp], device=self.device)
            wp.launch(smooth, (H, W), [temp, stride, 0, dst], device=self.device)
        wp.launch(finish, (H, W), [sharp, fine, diffuse, halo, self.sky, self.frame],
                  device=self.device)


class Lens(Exposure):
    def __init__(self, out, device):
        self.live = np.load(out/"aligned.npy", mmap_mode="r")
        self.stars = np.load(out/"stars.npy", mmap_mode="r")
        super().__init__(light(self.stars, self.live), device)

    def expose(self, t):
        bulge = self.live[2*t].reshape(2, LIVE, 3)[:, ND:ND+NB]
        self.pos.assign(np.vstack((self.stars[t], bulge.reshape(-1, 3))))
        self.project(*camera(t))
        return self.frame.numpy()


def encoder(out):
    ffmpeg = os.environ.get("FFMPEG_EXE") or shutil.which("ffmpeg")
    if not ffmpeg:
        ffmpeg = next((out.parent/"video-tools/imageio_ffmpeg/binaries").glob("ffmpeg*.exe"), None)
    if not ffmpeg:
        raise FileNotFoundError("Set FFMPEG_EXE to FFmpeg with libx264")
    return [str(ffmpeg), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]


def render(out, device):
    lens = Lens(out, device)
    tmp = out/"P07.partial.mp4"
    args = encoder(out) + ["-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15",
                           "-threads", "6", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(tmp)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as ff:
        for t in range(DURATION+1):
            frame = lens.expose(t)
            ff.stdin.write(frame)
            if t in (0, 230, 324, 420, 524, 650, 800, 1200):
                subprocess.run(encoder(out) + ["-frames:v", "1", str(out/f"frame-{t}.png")],
                               input=frame.tobytes(), check=True)
            if t % 100 == 0:
                print(f"Rendered {t} Myr", flush=True)
    if ff.returncode:
        raise RuntimeError("Film encoding failed")
    os.replace(tmp, out/"P07-Galaxy-Collision.mp4")
