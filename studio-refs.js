'use strict';
// Mirrored in cody.py for offline use. Test both paths with test_cody.
const STUDIO_SHOTS = {
  "28": {
    "close": {
      "front": "angle-front",
      "left": "angle-left",
      "right": "angle-right",
      "rear": "angle-rear",
      "left-turn": "angle-left-turn",
      "right-turn": "angle-right-turn",
      "left-rear": "angle-left-rear",
      "right-rear": "angle-right-rear",
      "above": "angle-above",
      "below": "angle-below"
    },
    "wide": {
      "front": "angle-whole-front",
      "left": "angle-whole-left",
      "right": "angle-whole-right",
      "rear": "angle-whole-rear"
    },
    "action": {
      "laugh": "angle-laugh",
      "sing": "after-echo",
      "shout": "spin-shout",
      "breath": "angle-breath",
      "ear": "angle-silver",
      "hands": "angle-cuff",
      "run": "bird-dash",
      "sit": "after-layby",
      "walk": "after-jetty"
    },
    "identity": "Platinum shag with dark roots. Keep the fine hair at the nape."
  },
  "45": {
    "close": {
      "front": "sky-mid",
      "left": "sky-blue",
      "right": "sky-lock",
      "rear": "sky-neck"
    },
    "wide": {
      "front": "move-tall",
      "left": "move-port",
      "right": "move-starboard",
      "rear": "move-away"
    },
    "action": {
      "laugh": "sky-buried",
      "shout": "move-crest",
      "hands": "move-knot",
      "sit": "sky-atlas",
      "walk": "sky-rustcircle"
    },
    "identity": "Platinum hair, lightly freckled skin and fine lines at the eyes."
  },
  "70": {
    "close": {
      "front": "wheel-seventy",
      "left": "wheel-near",
      "right": "wheel-far",
      "rear": "wheel-nape"
    },
    "wide": {
      "rear": "wheel-gravel",
      "right": "wheel-chalk"
    },
    "action": {
      "laugh": "wheel-truing",
      "sit": "wheel-cage",
      "walk": "wheel-gravel",
      "hands": "wheel-teaspoon",
      "balance": "wheel-chalk"
    },
    "identity": "Silver-white hair with pewter roots, white brows, weathered cheeks and deep smile lines."
  }
};
const ANGLE_LABELS = {
  "front": "Front view",
  "left": "Left profile",
  "right": "Right profile",
  "rear": "View from behind",
  "left-turn": "Left three-quarter view",
  "right-turn": "Right three-quarter view",
  "left-rear": "Rear three-quarter view from the left",
  "right-rear": "Rear three-quarter view from the right",
  "above": "View from above",
  "below": "Low angle"
};
const ANGLE_CUES = [
  [
    "(left|right)[ -](?:rear|back)|(?:rear|back)[ -](left|right)",
    "rear-turn"
  ],
  [
    "(left|right)[ -](?:three[ -]quarter|3/4|turn)|(?:three[ -]quarter|3/4)[ -](left|right)",
    "turn"
  ],
  [
    "(?:from )?behind|rear(?: view)?|back (?:of (?:the )?head|to (?:us|(?:the )?camera))|turns? away|(?:walks?|runs?|moves?) away",
    "rear"
  ],
  [
    "overhead|top[ -]down|from above|high angle|bird.s.eye",
    "above"
  ],
  [
    "worm.s.eye|from below|low angle|floor level",
    "below"
  ],
  [
    "(left|right)[ -](?:profile|cheek|temple|side of (?:the )?face)|(?:faces?|facing|turns?|turning|looks?|looking) (?:(?:to|towards) )?(?:the |his |her |their |camera |frame )?(left|right)",
    "profile"
  ]
];
const ACTION_CUES = [
  [
    "sing",
    "sing|sings|singing|sang|sung|belts?|croons?|vocals?|lip[ -]?sync(?:s|ing)?"
  ],
  [
    "laugh",
    "laugh(?:s|ing|ed)?|grin(?:s|ning)?|smil(?:e|es|ing)"
  ],
  [
    "shout",
    "shout(?:s|ing)?|yell(?:s|ing)?|scream(?:s|ing)?"
  ],
  [
    "breath",
    "breath(?:e|es|ing)?|exhal(?:e|es|ing)|inhal(?:e|es|ing)"
  ],
  [
    "ear",
    "ear(?:ring)?s?|silver drops?"
  ],
  [
    "balance",
    "balanc(?:e|es|ing)|dance|dances|dancing"
  ],
  [
    "run",
    "run|runs|running|sprint(?:s|ing)?"
  ],
  [
    "walk",
    "walk(?:s|ing)?|stride|strides|striding"
  ],
  [
    "sit",
    "sit|sits|sitting|seated"
  ],
  [
    "hands",
    "hands?|fingers?|cuffs?"
  ]
];

function studioCue(pattern,action) {
  return new RegExp('\\b(?:'+pattern+')\\b','i').exec(action);
}

function studioAngle(angle='auto', action='') {
  if (angle !== 'auto') {
    if (!Object.prototype.hasOwnProperty.call(ANGLE_LABELS,angle)) throw new Error('Choose a listed studio angle.');
    return angle;
  }
  for (const [pattern, view] of ANGLE_CUES) {
    const match=studioCue(pattern,action);
    if (!match) continue;
    if (match.length>1) return (match[1] || match[2]).toLowerCase()+({profile:'', turn:'-turn', 'rear-turn':'-rear'})[view];
    return view;
  }
  return 'front';
}

function studioRefs(age=28, angle='auto', framing='close', action='') {
  const table=STUDIO_SHOTS[Number(age ?? 28)];
  if (!table) return [];
  const view=studioAngle(angle,action), side=view.split('-')[0];
  const nearest=view.endsWith('-rear')?'rear':table.close[side]?side:'front';
  const stems=[];
  if (framing==='wide' && table.wide[nearest]) stems.push(table.wide[nearest]);
  stems.push(table.close[view] || table.close[nearest]);
  if (['left','right'].includes(side) && side!==nearest) stems.push(table.close[side]);
  stems.push(table.close.front);
  if (framing==='wide' && !table.wide[nearest]) stems.push(table.wide.rear);
  for (const [key, pattern] of ACTION_CUES) {
    if (table.action[key] && studioCue(pattern,action)) {
      stems.push(table.action[key]);
      break;
    }
  }
  return [...new Set(stems)].map(stem=>stem+'.webp');
}
