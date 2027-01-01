Paused on 1 January 2027: films first. This folder is the newer way of making the people (heavy cloth, light budget). The trial people and the cloth tiles are in data/florence/people/next. Paths that begin with work/ stood for a working folder outside the repository.

# People: state when work stopped (1 January 2027, to save credits)
The films use the people in the repository. Nothing in this folder is in the repository yet.

## Where
- Tools: dev/tools/people (not copied to the repository's tools/people)
- Finished trials: new3/ (bartolo, vanni, nannina, canonico; 2 movements each)
- Shared cloth pictures: fab3/ (made by relief.py)
- Test scripts t2.py, build.sh, shot.sh: work/tmp/people (temporary)

## Works
- heavy.py, heavy.c: cloth with weight, pleats held under a level belt, cloth hanging over it. Seen good on bartolo (gown) and vanni (tunic), also in 8 frames of the walk.
- light.py: 25,000 / 6,000 / 1,500 / 580 / 240 triangles, one normal and one wear picture of 1024.
- relief.py and near.py: thread, nap and cockle in the light. Only the offline picture tool reads them, not the browser.
- Hole check: bartolo 0.06 cm2, vanni 0.96 cm2 in the mean view.

## Known faults
- canonico: in new3 the surplice has fallen round his feet. Neck edge is now pinned (neckrim in cast.py), NOT tested. Do not use the file.
- nannina: in new3 the skirt comes through the apron, flour too white. Fixes written (under() in heavy.py, lived.py), NOT tested.
- Blotches too strong, worst on black and slate. Made weaker in near.py and lived.py, NOT looked at.
- bartolo: small piece of shirt comes through on the chest. Cloth distance raised to 9.2 mm, NOT rebuilt.
- Purse is a smooth egg and can sink into the cloth. Hem has no thickness. Women's cheeks were too red (changed, not looked at).
- Unbelted gowns (bono), prete and antonio: new cloth never seen finished. prete may be half built.
- docs/PEOPLE.md in the repository describes the older, heavier method.

## Next steps
1. Rebuild nannina and canonico, build prete and antonio, look once at each.
2. One picture of man, tunic, woman at 3.4 m and 8 m, and sleeve and skirt at 1.5 m. Owner says yes or no.
3. All others with all movements, one at a time: 4 to 10 minutes each for only 2 movements.
4. Priests and friars by church (coordinator's list), then the crowd plan once: walls.py, then crowd.py.
5. Copy tools and fab3 to the repository, make dyes.json again, teach people.js the new pictures, rewrite docs/PEOPLE.md.

## Commands (in dev/tools/people)
- Build: CLIPS=walk,talk PEOPLE_OUT=work/people/new3/ python3 -B cast.py nannina   (without CLIPS: all movements)
- Look: python3 -B near.py out.png nannina:0:15:talk:.1 view=body size=460,880 samples=40 folder=work/people/new3/ fabs=work/people/fab3/
- Holes: python3 -B holes.py work/people/new3/ nannina
- Cloth pictures: python3 -B relief.py work/people/fab2 work/people/fab3
