import numpy as np
R = '$VIBECUT_SHOW_ROOT'
z = np.load(R + '/_derived/people/Nikon/13-Separate Ways.npz', allow_pickle=True)
tid = z['track_id']; fi = z['frame_idx']; box = z['box'] * 2.0; kp = z['kp'].copy(); kp[:, :, :2] *= 2.0; t = fi / 10.0
def role_rows():
    """per detection: role by geometry (Nikon source px)"""
    cx = (box[:, 0] + box[:, 2]) / 2; h = box[:, 3] - box[:, 1]; bot = box[:, 3]; top = box[:, 1]
    role = np.array(['aud'] * len(cx), dtype=object)
    stage = (bot < 1960) & (top < 1150)
    role[(cx < 420) & (top < 1000) & (h > 500)] = 'keys'
    role[(tid == 6)] = 'guitar'
    role[np.isin(tid, [2, 55])] = 'bass'
    role[np.isin(tid, [86, 101, 128])] = 'drums'
    return role
role = role_rows()
if __name__ == '__main__':
    for a in range(0, 336, 4):
        m = (t >= a) & (t < a + 4); s = f'{a:3d}'
        for r in ('keys', 'guitar', 'bass', 'drums'):
            mm = m & (role == r)
            if mm.sum() < 3: s += f' | {r}: -'; continue
            b = box[mm]; w = kp[mm][:, [9, 10], :2]; hd = kp[mm][:, :5, :2].mean(1)
            mot = float(np.abs(np.diff(w, axis=0)).mean()) if mm.sum() > 2 else 0
            s += f' | {r}: x {int(b[:,0].min())}-{int(b[:,2].max())} y {int(np.median(b[:,1]))}-{int(np.median(b[:,3]))} head {int(np.median(hd[:,0]))},{int(np.median(hd[:,1]))} mot {mot:.0f}'
        mm = m & (role == 'aud') & (box[:, 3] > 1900) & ((box[:, 3] - box[:, 1]) > 500)
        if mm.sum():
            s += f' | aud big: x {int(np.percentile(box[mm][:,0],5))}-{int(np.percentile(box[mm][:,2],95))} top {int(box[mm][:,1].min())}'
        print(s)
