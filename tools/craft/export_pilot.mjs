// Writes the joints the sculptor needs: node tools/craft/export_pilot.mjs > joints.json
import { PILOT, FRAME } from '../../src/craft/rig.js';
import { REST_LIMB } from '../../src/craft/parts.js';
const J = PILOT.joints; process.stdout.write(JSON.stringify({ shoulder: J.shoulder, elbow: REST_LIMB.elbow, wrist: J.wrist, hip: J.hip, knee: REST_LIMB.knee, ankle: J.ankle, headCentre: J.headCentre, neck: J.neck, head: J.head, bar: FRAME.grips.R, barRadius: FRAME.crossbar.radius }));
