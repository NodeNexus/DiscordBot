// Discord voice keeper: the rules of keep_connected() and the three commands of main.py.
const CHECK_EVERY_S = 30;
const CHANNELS = ['Study room', 'Lounge', 'Gaming'];
const HOME = 'Study room';

function keepConnected(s) {
  if (s.outage) return `I could not join ${HOME}: Discord did not answer in time`;
  if (s.in === HOME) return `I am in ${HOME}.`;
  const moved = s.in !== null;
  s.in = HOME;
  return moved ? `I am in ${HOME}.` : `I joined ${HOME}.`;
}

export default {
  speed: 6,
  note: 'Time runs 6 times faster here, so the check every 30 seconds comes every 5.',
  controls: [
    { type: 'buttons', id: 'kick', label: 'Disturb it', items: [['Lounge', 'Drag it to the lounge'], ['Gaming', 'Drag it to gaming'], ['out', 'Throw it out']] },
    { type: 'choice', id: 'who', label: 'You are', value: 'manager', options: [['manager', 'someone who manages channels'], ['member', 'a normal member']] },
    { type: 'buttons', id: 'slash', label: 'Commands', items: [['join', '/join'], ['leave', '/leave'], ['status', '/status']] },
    { type: 'switch', id: 'outage', label: 'Discord has an outage', value: false },
  ],
  create: () => ({ in: null, wanted: true, sinceCheck: CHECK_EVERY_S, up: 0, last: null, outage: false, console: ['Signed in as VoiceKeeper#0001'], chat: [] }),
  act: {
    kick(s, c, where) {
      if (s.in === null) return s.chat.push(['Server', 'The bot is in no voice channel right now.']);
      s.in = where === 'out' ? null : where;
      s.chat.push(['Server', where === 'out' ? 'You disconnected VoiceKeeper.' : `You moved VoiceKeeper to ${where}.`]);
    },
    slash(s, c, name) {
      s.chat.push(['You', `/${name}`]);
      if (name !== 'status' && c.who !== 'manager') return s.chat.push(['Discord', 'You do not have permission to use this command.']);
      if (name === 'join') { s.wanted = true; s.chat.push(['VoiceKeeper', keepConnected(s)]); }
      if (name === 'leave') { s.wanted = false; s.in = null; s.chat.push(['VoiceKeeper', 'I left. Use /join to bring me back.']); }
      if (name === 'status') s.chat.push(['VoiceKeeper', `In voice: ${s.in ? 'yes' : 'no'}. Delay: 42 ms. Up for ${Math.floor(s.up / 60)} min.`]);
    },
  },
  step(s, c, dt) {
    s.up += dt;
    if (c.outage && !s.outage) { s.in = null; }
    s.outage = c.outage;
    if ((s.sinceCheck += dt) < CHECK_EVERY_S) return;
    s.sinceCheck = 0;
    if (!s.wanted) return;
    const result = keepConnected(s);
    if (result !== s.last) s.console.push(result);
    s.last = result;
  },
  outputs: (s) => [['Wants to be in', s.wanted ? HOME : 'no channel'], ['Next check', `in ${Math.max(0, Math.ceil(CHECK_EVERY_S - s.sinceCheck))} s`]],
  mount(stage, { serial, el }, s) {
    const rooms = el('ul', { className: 'rooms' });
    stage.append(rooms);
    const chatBox = el('div', { className: 'short-serial' }), logBox = el('div', { className: 'short-serial' });
    stage.append(chatBox, logBox);
    const chat = serial(chatBox, { title: 'Answers, visible only to you' }), log = serial(logBox, { title: 'Console of the bot' });
    let shown = null;
    return () => {
      if (shown !== String(s.in)) {
        shown = String(s.in);
        rooms.replaceChildren(...CHANNELS.map((name) => el('li', {}, el('span', {}, name), s.in === name ? el('b', {}, 'VoiceKeeper') : '')));
      }
      while (s.chat.length) chat(s.chat.shift().join(': '));
      while (s.console.length) log(s.console.shift());
    };
  },
};
