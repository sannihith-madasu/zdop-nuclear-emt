"""Phase 3 fault study: sequence networks of the Phase 2c grid (normal case).
Lines split so a fault can sit anywhere. Returns 3I0, 3U0 and the angle at relays A-D."""
import numpy as np, math, cmath

w = 2*math.pi*50
V = 220e3
r1, x1, c1 = 0.0375, 0.32, 11.1e-9
r0, x0, c0 = 0.1855, 0.96, 6.66e-9

# source / element impedances (ohm, referred to 220 kV network)
Zn1 = complex(0.002*242e3**2/823.53e6, 0.20*242e3**2/823.53e6 + 0.13*242e3**2/850e6)
Zn0 = complex(0, 0.13*242e3**2/850e6)
Zg1 = complex(0.002*242e3**2/352.94e6, 0.155*242e3**2/352.94e6 + 0.12*242e3**2/400e6)
Zg0 = complex(0, 0.12*242e3**2/400e6)
Zw0 = complex(0, 0.12*242e3**2/160e6)
def zgrid(S, XR=10):
    Z = 220e3**2/S; X = Z*XR/math.sqrt(1+XR**2); return complex(X/XR, X)
Zsub0 = complex(0.0, 0.12*220e3**2/400e6 + 0.002*220e3**2/400e6)

# lines: name -> (from, to, km)   (direction = relay CT direction where a relay exists)
LINES = {'P': ('S1', 'S2', 80), 'L1': ('S2', 'S4', 60), 'L2': ('S1', 'S3', 50),
         'L3': ('S3', 'S5', 40), 'L4': ('S4', 'G', 40)}
# relays: name -> (line, end bus)  current measured from end bus into the line
RELAYS = {'A': ('P', 'S1'), 'B': ('P', 'S2'), 'C': ('L1', 'S2'), 'D': ('L2', 'S1')}

def network(case):
    """case dict: Sgrid, gas_on, wind_on, earthed (set of substations), loads_pf (ignored in faults)"""
    buses = ['S1', 'S2', 'S3', 'S4', 'S5', 'G']
    sh1 = {b: 0j for b in buses}; sh0 = {b: 0j for b in buses}
    sh1['S1'] += 1/Zn1; sh0['S1'] += 1/Zn0
    if case['gas_on']:
        sh1['G'] += 1/Zg1; sh0['G'] += 1/Zg0
    sh0['S5'] += 1/Zw0                                    # wind step-up YN is always connected
    zg = zgrid(case['Sgrid']); sh1['S3'] += 1/zg; sh0['S3'] += 1/zg
    for s in case['earthed']:
        sh0[s] += 1/Zsub0
    return buses, sh1, sh0

def build(buses, sh, seq, fault=None):
    """fault = (line, alpha) inserts node 'F' at alpha (0..1) from the line's 'from' bus"""
    nodes = list(buses) + (['F'] if fault else [])
    ix = {b: i for i, b in enumerate(nodes)}; n = len(nodes)
    Y = np.zeros((n, n), complex)
    z = complex(r1, x1) if seq == 1 else complex(r0, x0)
    c = c1 if seq == 1 else c0
    segs = []
    for name, (a, b, L) in LINES.items():
        if fault and fault[0] == name:
            al = min(max(fault[1], 1e-4), 1-1e-4)
            segs += [(name, a, 'F', L*al), (name, 'F', b, L*(1-al))]
        else:
            segs.append((name, a, b, L))
    for name, a, b, L in segs:
        i, j = ix[a], ix[b]; y = 1/(z*L); ysh = 1j*w*c*L/2
        Y[i, i] += y + ysh; Y[j, j] += y + ysh; Y[i, j] -= y; Y[j, i] -= y
    for b, ys in sh.items():
        Y[ix[b], ix[b]] += ys
    Y += np.eye(n)*1e-12
    return nodes, ix, Y, segs, z, c

def relay_current(Vn, ix, segs, z, c, relay):
    line, bus = RELAYS[relay]
    for name, a, b, L in segs:
        if name != line:
            continue
        if a == bus:
            return (Vn[ix[a]] - Vn[ix[b]])/(z*L) + Vn[ix[a]]*1j*w*c*L/2
        if b == bus:
            return (Vn[ix[b]] - Vn[ix[a]])/(z*L) + Vn[ix[b]]*1j*w*c*L/2
    raise ValueError

def fault(case, line, alpha, kind='AG', Rf=0.0, Vpre=1.02):
    buses, sh1, sh0 = network(case)
    nodes, ix, Y1, s1, z1, cc1 = build(buses, sh1, 1, (line, alpha))
    _, _, Y0, s0, z0, cc0 = build(buses, sh0, 0, (line, alpha))
    Z1 = np.linalg.inv(Y1); Z0 = np.linalg.inv(Y0); Z2 = Z1
    f = ix['F']; E = Vpre*V/math.sqrt(3)
    if kind == 'AG':
        I0 = E/(Z1[f, f] + Z2[f, f] + Z0[f, f] + 3*Rf); I1 = I2 = I0
    elif kind == 'BCG':
        Z0e = Z0[f, f] + 3*Rf
        I1 = E/(Z1[f, f] + Z2[f, f]*Z0e/(Z2[f, f] + Z0e))
        I2 = -I1*Z0e/(Z2[f, f] + Z0e); I0 = -I1*Z2[f, f]/(Z2[f, f] + Z0e)
    V0 = -Z0[:, f]*I0
    out = {'If3I0': abs(3*I0)}
    for r in RELAYS:
        I0r = relay_current(V0, ix, s0, z0, cc0, r)
        U0 = V0[ix[RELAYS[r][1]]]
        ang = (math.degrees(cmath.phase(3*U0) - cmath.phase(3*I0r))) % 360
        out[r] = (abs(3*I0r), abs(3*U0), ang)
    return out

NORMAL = dict(Sgrid=2e9, gas_on=True, earthed={'S1', 'S2', 'S4'})
HR = dict(Sgrid=0.5e9, gas_on=False, earthed={'S1', 'S2', 'S4'})

if __name__ == '__main__':
    for case_name, case in [('NORMAL', NORMAL), ('HR', HR)]:
        print('=====', case_name)
        for (ln, al, tag) in [('P', 0.5, 'K1 mid P'), ('P', 0.999, 'P end at Sub2'), ('P', 0.001, 'P end at Sub1'),
                              ('L1', 5/60, 'K2 L1 5km'), ('L1', 0.001, 'L1 start Sub2'), ('L1', 0.999, 'L1 end Sub4'),
                              ('L4', 0.5, 'K3 mid L4'), ('L2', 5/50, 'K4 L2 5km'), ('L2', 0.001, 'L2 start Sub1'), ('L3', 0.5, 'L3 mid')]:
            o = fault(case, ln, al)
            print(f"{tag:16s} If={o['If3I0']/1e3:6.2f}kA | " + ' | '.join(
                f"{r}: 3I0={o[r][0]/1e3:6.3f}kA 3U0={o[r][1]/1e3:6.1f}kV ang={o[r][2]:5.1f}" for r in 'ABCD'))
