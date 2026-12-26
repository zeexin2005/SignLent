/**
 * SignLent BIM survey website (Google Apps Script web app)
 *
 * SETUP (one time, on a computer):
 * 1. Go to https://script.google.com and click "New project".
 * 2. Replace the code in Code.gs with this file.
 * 3. Click + next to "Files" > HTML, name it exactly: Index
 *    and paste the contents of Index.html into it. Save.
 * 4. Choose the function "setup" and click Run. Allow access.
 *    This creates a Google Sheet called "SignLent Survey Responses" in your Drive.
 * 5. Click Deploy > New deployment > type "Web app".
 *    Execute as: Me. Who has access: Anyone. Click Deploy.
 * 6. Copy the Web app URL: that is your survey website.
 *
 * To change questions later, edit QUESTIONS below, run setup again (it updates the
 * sheet headers), then Deploy > Manage deployments > Edit > Version: New version.
 */

var SHEET_NAME = 'Responses';

// One list of questions, used by both the page and the server checks.
// showIf: the question appears only when ANY listed condition is met.
var QUESTIONS = [
  { section: 'About you' },
  { id: 'year', header: 'Year of study', type: 'radio', required: true,
    label: 'Which year are you in?',
    options: ['Foundation / Diploma', 'Year 1', 'Year 2', 'Year 3', 'Year 4 and above', 'Postgraduate'] },
  { id: 'field', header: 'Field of study', type: 'radio', required: true,
    label: 'What do you study?',
    options: ['Computing / IT', 'Engineering', 'Business', 'Health sciences', 'Education', 'Arts and social sciences', 'Other'] },

  { section: 'You and sign language' },
  { id: 'knows', header: 'BIM level', type: 'radio', required: true,
    label: 'Do you know any BIM (Bahasa Isyarat Malaysia)?',
    options: ['Not at all', 'A few signs (e.g. "hello", "thank you")', 'I can have simple conversations', 'I am fluent'] },
  { id: 'myth1', header: 'T/F: same in every country', type: 'radio', required: true,
    label: 'True or false: sign language is the same in every country.',
    options: ['True', 'False', 'Not sure'] },
  { id: 'myth2', header: 'T/F: BIM has own grammar', type: 'radio', required: true,
    label: 'True or false: BIM has its own grammar. It is not just Malay words signed one by one.',
    options: ['True', 'False', 'Not sure'] },
  { id: 'met', header: 'Interacted with Deaf person', type: 'radio', required: true,
    label: 'Have you ever interacted with a Deaf or hard-of-hearing person?',
    options: ['Yes, often', 'Yes, a few times', 'No'] },
  { id: 'how', header: 'How they communicated', type: 'checkbox', required: false,
    label: 'How did you communicate? (Tick all that apply)',
    showIf: [{ id: 'met', in: ['Yes, often', 'Yes, a few times'] }],
    options: ['Writing or texting', 'Gestures', 'Sign language', 'Lip reading', 'Through an interpreter or friend', 'We could not really communicate'] },
  { id: 'confidence', header: 'Confidence (1-5)', type: 'scale', required: true,
    label: 'If a Deaf student started a conversation with you today, how confident would you feel?',
    min: 1, max: 5, minLabel: 'Not at all', maxLabel: 'Very confident' },

  { section: 'Learning BIM' },
  { id: 'interest', header: 'Interested in learning', type: 'radio', required: true,
    label: 'Are you interested in learning basic BIM?',
    options: ['Yes', 'Maybe', 'No'] },
  { id: 'barriers', header: 'Barriers', type: 'checkbox', required: false,
    label: 'What has stopped you from learning BIM so far? (Tick all that apply)',
    options: ['I did not know where to learn', 'Classes cost too much', 'No time', 'I did not think I needed it', 'No one to practise with', 'I just have not started'] },
  { id: 'useful', header: 'Where BIM would help', type: 'checkbox', required: false,
    label: 'Where do you think basic BIM would be useful for you? (Tick all that apply)',
    options: ['On campus', 'Part-time job / customer service', 'My future career', 'Healthcare settings', 'With family or friends', 'Volunteering', 'Not sure'] },
  { id: 'course', header: 'Join 3-session course', type: 'radio', required: true,
    label: 'Would you join a free 3-session BIM course?',
    info: ['Taught by a Deaf instructor, on campus:', 'Fingerspelling A–Z and Deaf culture', 'Greetings, introductions and numbers', 'Everyday phrases and simple conversations'],
    showIf: [{ id: 'interest', in: ['Yes', 'Maybe'] }],
    options: ['Yes, count me in!', 'Maybe, depends on the timing', 'No'] },
  { id: 'format', header: 'Preferred format', type: 'radio', required: false,
    label: 'Which format do you prefer?',
    showIf: [{ id: 'course', in: ['Yes, count me in!', 'Maybe, depends on the timing'] }],
    options: ['In person', 'Online', 'A mix of both'] },
  { id: 'time', header: 'Free times', type: 'checkbox', required: false,
    label: 'When are you usually free? (Tick all that apply)',
    showIf: [{ id: 'course', in: ['Yes, count me in!', 'Maybe, depends on the timing'] }],
    options: ['Weekday daytime (between classes)', 'Weekday evenings', 'Weekends'] },
  { id: 'app', header: 'Would use practice app', type: 'radio', required: false,
    label: 'After the course, would you use a free app to keep practising BIM?',
    showIf: [{ id: 'interest', in: ['Yes', 'Maybe'] }],
    options: ['Yes', 'Maybe', 'No'] },
  { id: 'volunteer', header: 'Volunteer interest', type: 'radio', required: false,
    label: 'Would you like to help as a SignLent volunteer?',
    showIf: [{ id: 'interest', in: ['Yes', 'Maybe'] }],
    options: ['Yes', 'Maybe', 'No'] },
  { id: 'email', header: 'Email', type: 'email', required: false,
    label: 'Leave your email and we will keep you updated',
    showIf: [
      { id: 'course', in: ['Yes, count me in!', 'Maybe, depends on the timing'] },
      { id: 'volunteer', in: ['Yes', 'Maybe'] }
    ] },
  { id: 'comments', header: 'Comments', type: 'text', required: false,
    label: 'Anything you would like to learn, or anything you want to tell us? (Optional)' }
];

function questionItems_() {
  return QUESTIONS.filter(function (q) { return q.id; });
}

function setup() {
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty('SHEET_ID');
  var ss = id ? SpreadsheetApp.openById(id) : SpreadsheetApp.create('SignLent Survey Responses');
  var sheet = ss.getSheetByName(SHEET_NAME) || ss.getSheets()[0].setName(SHEET_NAME);
  var headers = ['Timestamp'].concat(questionItems_().map(function (q) { return q.header; }), ['Agreed to be contacted']);
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold');
  sheet.setFrozenRows(1);
  props.setProperty('SHEET_ID', ss.getId());
  Logger.log('Responses sheet: ' + ss.getUrl());
}

function doGet() {
  var t = HtmlService.createTemplateFromFile('Index');
  t.questionsJson = JSON.stringify(QUESTIONS).replace(/</g, '\\u003c');
  return t.evaluate()
    .setTitle('SignLent | Do you know BIM?')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

function isShown_(q, data) {
  if (!q.showIf) return true;
  return q.showIf.some(function (c) {
    var v = data[c.id];
    return typeof v === 'string' && c.in.indexOf(v) >= 0;
  });
}

function submitResponse(data) {
  if (!data || typeof data !== 'object') throw new Error('Invalid response.');
  var row = [new Date()];
  var hasEmail = false;

  questionItems_().forEach(function (q) {
    var shown = isShown_(q, data);
    var v = shown ? data[q.id] : '';
    var out = '';

    if (q.type === 'radio') {
      v = typeof v === 'string' ? v : '';
      if (v && q.options.indexOf(v) < 0) throw new Error('Invalid answer.');
      out = v;
    } else if (q.type === 'checkbox') {
      v = Array.isArray(v) ? v : [];
      v.forEach(function (x) { if (q.options.indexOf(x) < 0) throw new Error('Invalid answer.'); });
      out = v.join('; ');
    } else if (q.type === 'scale') {
      var n = Number(v);
      if (v !== '' && v != null && !(n >= q.min && n <= q.max && Math.round(n) === n)) throw new Error('Invalid answer.');
      out = (v === '' || v == null) ? '' : n;
    } else if (q.type === 'email') {
      out = String(v || '').trim().slice(0, 200);
      if (out) {
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(out)) throw new Error('Please enter a valid email.');
        if (data.consent !== true) throw new Error('Please tick the box to agree to be contacted.');
        hasEmail = true;
      }
    } else if (q.type === 'text') {
      out = String(v || '').trim().slice(0, 500);
    }

    if (shown && q.required && (out === '' || out == null)) throw new Error('Please answer all required questions.');
    // Stop spreadsheet formulas being injected through free text
    if (typeof out === 'string' && /^[=+\-@]/.test(out)) out = "'" + out;
    row.push(out);
  });
  row.push(hasEmail ? 'Yes' : '');

  var id = PropertiesService.getScriptProperties().getProperty('SHEET_ID');
  if (!id) throw new Error('The survey is not set up yet.');
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    SpreadsheetApp.openById(id).getSheetByName(SHEET_NAME).appendRow(row);
  } finally {
    lock.releaseLock();
  }
  return true;
}
