The pilot's hands: a real human hand (MakeHuman base mesh, CC0) closed round the bar until its flesh rests on the wood, then turned into a bare wooden hand: each finger free of its neighbour, dark hide in the joints, a dark band at the wrist.
Run in this folder, in this order (raw data in /home/user/data, never in the repository):
1. `python3 close.py 0.20 0.012 /home/user/data/craft/pilot/hand_posed.npz`   wrist turn and slide on the bar; solves every finger joint
2. `python3 field.py`                          signed distance to the skin, 0.6 mm
3. `python3 wood.py`                           fingers parted, nails planed away, joints, wrist band -> /home/user/data/craft/pilot/hand_sdf.npz
4. `python3 ../sculpt.py /home/user/data/craft/pilot/joints.json ../../../tex/craft/pilot low medium high ultra cine part=hand`
The owner's render of a flying machine was the visual reference for pose and look; no geometry of that model was used.
`leather.py` is the earlier gloved version, kept but no longer used (`sculpt.py` now needs the two fields that `wood.py` writes).
