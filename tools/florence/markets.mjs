// The markets of a working Monday, April 1505 (docs/STREET_LIFE.md): stalls close together in crooked rows, each row its trade; the cloth over them no wider than the stall [G, rule of 1415].
// row: { a, b: ends of the line on which the stalls stand, face: +1 they look to the left of a->b seen from above with north up, -1 to the right, goods, roof: share with a cloth over them, gap: share of places left to country people on the ground }
const W = (s) => s.split(' ');
const GREEN = W('fruit vegbench flowers fruit trestle.0 heapbaskets fruit onions vegbench flowers'), MEAT = W('hamrail cheeses birdbaskets hamrail trestle.5 birdbaskets finches'), EARTH = W('majol jars basketware majol trestle.1 pansrow trestle.7 jars'), CLOTH = W('oldclothes trestle.3 measuring oldclothes trestle.6 tray bales'), DRY = W('trestle.2 oiljars grain cheeses trestle.2 fruit oiljars');
export const MARKETS = [
  { name: 'Mercato Vecchio', box: [-187, 121.5, -131, 174.5], edge: 2.9, rows: [
    { a: [-183, 126.1], b: [-142, 125.6], face: 1, goods: GREEN, roof: .86, gap: .10 }, { a: [-183.5, 131.4], b: [-146, 131.2], face: -1, goods: [...GREEN.slice(3), ...DRY], roof: .9, gap: .06 },
    { a: [-181.9, 136.2], b: [-182.3, 160], face: 1, goods: [...DRY, ...MEAT], roof: .92, gap: .05 }, { a: [-175.6, 136], b: [-175.2, 155.5], face: -1, goods: MEAT, roof: .8, gap: .08 },
    { a: [-144.4, 130.5], b: [-144.6, 155], face: 1, goods: CLOTH, roof: .9, gap: .05 }, { a: [-137.8, 131], b: [-137.2, 139.5], face: -1, goods: W('changer changer tray'), roof: .35, gap: .0 }, { a: [-137.7, 146], b: [-138.1, 164], face: -1, goods: [...CLOTH, 'pansrow', 'trestle.4'], roof: .85, gap: .08 },
    { a: [-171.5, 157.6], b: [-144.5, 157.2], face: 1, goods: [...CLOTH.slice(1), ...EARTH], roof: .9, gap: .05 }, { a: [-178.5, 163.0], b: [-145, 162.8], face: -1, goods: EARTH, roof: .88, gap: .07 },
    { a: [-182.5, 165.9], b: [-146, 166.2], face: 1, goods: [...EARTH.slice(2), ...GREEN], roof: .82, gap: .14 }, { a: [-182, 171.3], b: [-142, 171.5], face: -1, goods: [...GREEN, ...EARTH.slice(4)], roof: .6, gap: .25 }] },
  // open square: the money changers' tables with their green cloths and the silk and cloth dealers; its loggia was built forty years later
  { name: 'Mercato Nuovo', box: [-156, 320, -128, 364], edge: 2.6, rows: [
    { a: [-150.5, 326.5], b: [-134.5, 326], face: 1, goods: W('changer measuring changer tray changer'), roof: .3, gap: .1 }, { a: [-151, 333.6], b: [-134, 333.4], face: -1, goods: W('changer bales changer measuring'), roof: .45, gap: .1 },
    { a: [-151, 340.5], b: [-134, 340.2], face: 1, goods: W('trestle.3 measuring bales trestle.3 tray'), roof: .8, gap: .12 }, { a: [-151.5, 347.5], b: [-133.5, 347], face: -1, goods: W('measuring trestle.6 trestle.3 oldclothes'), roof: .8, gap: .1 }, { a: [-151, 354.5], b: [-134, 354.5], face: 1, goods: W('trestle.3 tray flowers measuring'), roof: .6, gap: .25 }] },
  // corn market: "where bread and corn were sold" (Landucci, 1497)
  { name: 'Piazza del Grano', box: [52, 478, 78, 508], edge: 2.2, rows: [{ a: [57.5, 484], b: [57.5, 505], face: 1, goods: W('grain grain trestle.2 grain'), roof: .6, gap: .1 }, { a: [66.5, 491], b: [67, 505], face: -1, goods: W('grain trestle.2 grain'), roof: .55, gap: .2 }] },
  // the open space that lies on our map behind the Strozzi palace; the exact old square is not known here [E]
  { name: 'Piazza delle Cipolle', box: [-252, 131, -232, 156], edge: 1.6, rows: [{ a: [-246.6, 135], b: [-246.8, 150], face: 1, goods: W('onions'), roof: .25, gap: .2 }, { a: [-239.6, 135], b: [-239.4, 150], face: -1, goods: W('onions onions heapbaskets'), roof: .25, gap: .25 }] },
  // stalls round the Baptistery "almost within the sacred portals" [G], and the squares of San Lorenzo and Santa Maria Novella: a few only
  { name: 'by the Baptistery', box: [-120, 24, -62, 60], edge: 2.4, rows: [{ a: [-112, 42], b: [-88, 46], face: 1, goods: W('trestle.2 flowers fruit tray heapbaskets'), roof: .7, gap: .3 }] },
  { name: 'San Lorenzo', box: [-195, -268, -66, -160], edge: 3, rows: [{ a: [-176, -236], b: [-112, -232], face: 1, goods: [...GREEN, ...EARTH], roof: .7, gap: .35 }, { a: [-170, -229], b: [-120, -226], face: -1, goods: [...DRY, ...CLOTH], roof: .7, gap: .35 }] },
  { name: 'Santa Maria Novella', box: [-580, -110, -470, 30], edge: 5, rows: [{ a: [-548, -2], b: [-512, 8], face: 1, goods: [...GREEN, 'trestle.2', 'jars'], roof: .6, gap: .35 }] },
  { name: 'Santa Croce', box: [366, 418, 576, 516], edge: 5, rows: [{ a: [392, 486], b: [430, 490], face: 1, goods: [...EARTH, ...GREEN], roof: .6, gap: .4 }] },
  { name: 'Santo Spirito', box: [-732, 686, -620, 770], edge: 4, rows: [{ a: [-700, 722], b: [-672, 738], face: 1, goods: [...GREEN, 'trestle.2', 'basketware'], roof: .65, gap: .3 }] },
];
// country people who have just come in by a city gate and sit down with their baskets where the street is widest; pedlars with trays on squares and at the bridges [E; that duties were taken at the gates: G]
export const GATES = [['San Frediano', -1232, 277], ['alla Croce', 1146, 260], ['San Gallo', 470, -1118], ['al Prato', -1180, -470], ['Romana', -1118, 1348], ['San Niccolo', 690, 930]];
export const PEDLARS = [[-60, 372], [-34, 398], [-95, 20], [-70, 46], [12, 66], [-150, -214], [-520, -40], [-540, 10], [400, 470], [450, 455], [395, -398], [-212, 522], [-246, 612], [-385, 330], [-470, 462], [-660, 245], [-745, 398], [305, 690], [-640, 880], [-690, 712], [200, -520], [-980, 470], [700, 215], [-145, 350], [-120, 180]];
