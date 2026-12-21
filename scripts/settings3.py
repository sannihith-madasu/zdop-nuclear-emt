"""Phase 3 settings: four-stage ZDOP for relays A, B; simplified two/three-stage
directional earth-fault for adjacent relays C (Line 1 at Sub2) and D (Line 2 at Sub1).
Method: Russian practice (RD 153-34.0-35.???/Chernobrovov) as in the brief: k_ots (reliability)
1.3 for stage I, 1.1 for stages II/III; grading margin 0.35-0.4 s; sensitivity k_ch >= 1.5
(stage protecting own line end), >= 1.2 (back-up for adjacent line end)."""
import numpy as np
from fault3 import fault, NORMAL, HR

CT = 1500/5
def i0(case, line, a, r, kinds=('AG', 'BCG')):
    return max(fault(case, line, a, k)[r][0] for k in kinds)
def i0min(case, line, a, r):
    return min(fault(case, line, a, k)[r][0] for k in ('AG', 'BCG'))

def reach(case, line, r, Iset, kind='AG', n=400):
    """fraction of the line (from the relay end) where 3I0 at relay >= Iset"""
    xs = np.linspace(0.001, 0.999, n)
    if fault(case, line, 0.001, kind)[r][0] < 1:  # orientation check
        pass
    from fault3 import RELAYS, LINES
    frm = LINES[line][0]; flip = RELAYS[r][1] != frm
    best = 0.0
    for x in xs:
        a = 1-x if flip else x
        if fault(case, line, a, kind)[r][0] >= Iset:
            best = x
    return best

S = {}
dt = 0.4          # grading margin, s
tI = 0.05         # stage I own time (relay + breaker-command allowance)

# ---------- adjacent relays (needed for coordination) ----------
# Relay C (Line 1 at Sub2, towards Sub4)
C_I = 1.3*i0(NORMAL, 'L1', 0.999, 'C')                 # above fault at Sub4 bus
C_II = i0min(HR, 'L1', 0.999, 'C')/1.5                  # sees Line-1 end with k_ch 1.5 in min regime
C_III = max(1.1*i0(NORMAL, 'L4', 0.999, 'C'), 0.0)      # back-up up to gas-plant end of Line 4
S['C'] = dict(I=(C_I, tI), II=(C_II, tI+dt), III=(C_III, tI+2*dt))
# Relay D (Line 2 at Sub1, towards Sub3)
D_I = 1.3*i0(NORMAL, 'L2', 0.999, 'D')
D_II = i0min(HR, 'L2', 0.999, 'D')/1.5
D_III = 1.1*i0(NORMAL, 'L3', 0.999, 'D')
S['D'] = dict(I=(D_I, tI), II=(D_II, tI+dt), III=(D_III, tI+2*dt))

# ---------- ZDOP relays A, B ----------
def zdop(r, far_bus_fault, adj_line, adj_relay, adj_from_far):
    """far_bus_fault: (line, alpha) fault on the protected line at the far bus
    adj_line: adjacent line leaving the far bus; adj_relay: its relay at the far bus"""
    # Stage I: detune from the most severe external fault = fault at far bus (start of adjacent line)
    a0 = 0.001 if adj_from_far else 0.999
    IextMax = max(i0(NORMAL, adj_line, a0, r), i0(NORMAL, *far_bus_fault, r))
    I1 = 1.3*IextMax
    # Stage II: coordinate with adjacent relay stage I: find point on adjacent line where
    # the adjacent relay's 3I0 equals its stage-I pickup (end of its zone), take 1.1 x 3I0 seen by r there
    Iadj = S[adj_relay]['I'][0]
    xs = np.linspace(0.001, 0.999, 300)
    pts = [(1-x if not adj_from_far else x) for x in xs]
    end = None
    for a in pts:
        if i0(NORMAL, adj_line, a, adj_relay) >= Iadj:
            end = a
    I_r_at_end = i0(NORMAL, adj_line, end, r) if end is not None else i0(NORMAL, adj_line, a0, r)
    I2 = 1.1*I_r_at_end
    # Stage III: coordinate with adjacent stage II the same way
    Iadj2 = S[adj_relay]['II'][0]; end2 = None
    for a in pts:
        if i0(NORMAL, adj_line, a, adj_relay) >= Iadj2:
            end2 = a
    I3 = 1.1*(i0(NORMAL, adj_line, end2, r) if end2 is not None else 0)
    # Stage IV: above residual unbalance in load mode: k_ots*k_per*k_nb*I_load
    Iload = 1199.0
    I4 = 1.25*2.0*0.05*Iload
    I3 = max(I3, 1.2*I4)           # keep stage order III > IV
    t = (tI, S[adj_relay]['I'][1]+dt, S[adj_relay]['II'][1]+dt, S[adj_relay]['II'][1]+2*dt)
    return dict(I=(I1, t[0]), II=(I2, t[1]), III=(I3, t[2]), IV=(I4, t[3]), adj_end=end)

S['A'] = zdop('A', ('P', 0.999), 'L1', 'C', True)
S['B'] = zdop('B', ('P', 0.001), 'L2', 'D', True)

# ---------- sensitivity (least favourable regime = HR, metallic AG/BCG min) ----------
def ksens(r):
    if r == 'A':
        own_end = min(i0min(NORMAL, 'P', 0.999, 'A'), i0min(HR, 'P', 0.999, 'A'))
        adj_end = min(i0min(NORMAL, 'L1', 0.999, 'A'), i0min(HR, 'L1', 0.999, 'A'))
    else:
        own_end = min(i0min(NORMAL, 'P', 0.001, 'B'), i0min(HR, 'P', 0.001, 'B'))
        adj_end = min(i0min(NORMAL, 'L2', 0.999, 'B'), i0min(HR, 'L2', 0.999, 'B'))
    s = S[r]
    return dict(own_end_I=own_end, adj_end_I=adj_end,
                kII=own_end/s['II'][0], kIII_own=own_end/s['III'][0], kIII_adj=adj_end/s['III'][0],
                kIV_own=own_end/s['IV'][0], kIV_adj=adj_end/s['IV'][0])

if __name__ == '__main__':
    for r in 'CD':
        print(r, {k: (round(v[0]), v[1]) for k, v in S[r].items()})
    for r in 'AB':
        s = S[r]
        print(f"Relay {r}:")
        for st in ['I', 'II', 'III', 'IV']:
            print(f"  stage {st:3s}: 3I0 = {s[st][0]:7.0f} A prim ({s[st][0]/CT:6.2f} A sec)  t = {s[st][1]:.2f} s")
        print('  adjacent stage-I zone end at alpha =', s['adj_end'])
        print('  sensitivity:', {k: round(v, 2) for k, v in ksens(r).items()})
        # stage I reach on protected line (normal / HR)
        print('  stage I reach normal/HR: %.0f%% / %.0f%%' % (100*reach(NORMAL, 'P', r, s['I'][0]), 100*reach(HR, 'P', r, s['I'][0])))
    # test checks
    for name, ln, a in [('K1 mid', 'P', 0.5), ('K2 L1 5km', 'L1', 5/60), ('K3 mid L4', 'L4', 0.5), ('K4 L2 5km', 'L2', 0.1)]:
        for cs, c in [('N', NORMAL), ('HR', HR)]:
            o = fault(c, ln, a, 'AG')
            print(f"{name:10s} {cs:2s} A 3I0={o['A'][0]:6.0f} ang={o['A'][2]:5.1f} | B 3I0={o['B'][0]:6.0f} ang={o['B'][2]:5.1f}")
