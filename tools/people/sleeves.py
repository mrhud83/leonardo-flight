"""Does every sleeve stay on its arm? python3 sleeves.py [names]. Solves every movement (or takes the kept ones), and says what person.run finds."""
import sys; from cast import *
for n in sys.argv[1:] or [k for k in CAST if not k.endswith('2')]:
    try: s, runs, _ = make(n)
    except Exception as e: print(n, 'failed', repr(e)[:160]); continue
    print(n, '; '.join(cn + ' ' + ' '.join(f'{b}{h * 100:.0f}/{q * 100:.0f}' for b, (h, q, f) in s.offlimb(r['g'], r['M'], r['X']).items() if max(h, q + .03) > .03) for cn, r in runs), 'REFUSED' if getattr(s, 'refused', 0) else '', flush=True)
