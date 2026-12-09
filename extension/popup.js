// Change API if you deploy the Flask app somewhere else (and add it to host_permissions in manifest.json)
var API = 'http://localhost:5000';
var $ = function (id) { return document.getElementById(id); };

function showError(msg) { var e = $('err'); e.textContent = msg || ''; e.hidden = !msg; }

function selectedText() {
  return chrome.tabs.query({ active: true, currentWindow: true }).then(function (tabs) {
    return chrome.scripting.executeScript({ target: { tabId: tabs[0].id }, func: function () { return String(window.getSelection()); } });
  }).then(function (res) { return (res && res[0] && res[0].result) || ''; }).catch(function () { return ''; });
}

$('go').onclick = function () {
  var btn = this; showError(''); $('out').hidden = true;
  btn.disabled = true;
  var pasted = $('text').value.trim();
  (pasted ? Promise.resolve(pasted) : selectedText()).then(function (text) {
    if (text.length < 40) throw new Error('Select the job description on the page first (at least 40 characters).');
    return fetch(API + '/api/analyze', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: text }) });
  }).then(function (r) { return r.json().then(function (d) { if (!r.ok) throw new Error(d.error || 'Request failed'); return d; }); })
    .then(function (d) {
      var v = $('verdict'); v.textContent = d.verdict + ' (' + d.score + '/100)'; v.className = 'verdict ' + d.level;
      var ul = $('flags'); ul.textContent = '';
      d.flags.slice(0, 5).forEach(function (f) { var li = document.createElement('li'); li.textContent = f.label; ul.appendChild(li); });
      if (!d.flags.length) { var li = document.createElement('li'); li.textContent = 'No rule-based red flags'; ul.appendChild(li); }
      $('out').hidden = false;
    })
    .catch(function (e) { showError(e.message.indexOf('Failed to fetch') > -1 ? 'Cannot reach the server. Is app.py running?' : e.message); })
    .then(function () { btn.disabled = false; });
};
