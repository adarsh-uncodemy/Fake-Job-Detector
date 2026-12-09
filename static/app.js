(function () {
  var $ = function (id) { return document.getElementById(id); };
  var COL = { real: '#1fa40d', suspicious: '#e08a00', fake: '#d64545' };
  var CIRC = 2 * Math.PI * 54;
  var FAKE = "URGENT HIRING!!! Work From Home Data Entry Executive\nEarn $500 per day with simple copy paste and form filling jobs. No experience needed. No interview, instant joining!\nTo confirm your seat pay a refundable registration fee of Rs 1500. Limited vacancies, apply now.\nSend your Aadhaar and bank account details on WhatsApp +91 98765 43210 or email hr.careers2026@gmail.com";
  var REAL = "Data Analyst - Bluepeak Analytics (Bengaluru, hybrid)\nAbout us: Bluepeak Analytics builds reporting tools for retail and logistics customers. We are a team of 120 people with offices in Bengaluru and Pune.\nResponsibilities: Build and maintain dashboards, write SQL queries for the product and finance teams, and present findings in weekly planning meetings.\nRequirements: Bachelor's degree in a quantitative field, 2+ years of experience with SQL and Python, clear written communication.\nBenefits: Health insurance, paid leave, learning budget, provident fund.\nHow to apply: Submit your resume on the careers page of our company website. Shortlisted candidates have two video interviews with the hiring team.";
  var gfg = $('gfg'); gfg.setAttribute('stroke-dasharray', CIRC); gfg.style.strokeDashoffset = CIRC;

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function showError(msg) { var e = $('err'); e.textContent = msg || ''; e.hidden = !msg; }

  $('text').addEventListener('input', function () { $('count').textContent = this.value.length + ' characters'; });
  $('ex-fake').onclick = function () { $('text').value = FAKE; $('text').dispatchEvent(new Event('input')); };
  $('ex-real').onclick = function () { $('text').value = REAL; $('text').dispatchEvent(new Event('input')); };

  $('go').onclick = function () {
    var btn = this; showError('');
    btn.disabled = true; btn.textContent = 'Analyzing…';
    fetch('/api/analyze', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: $('text').value }) })
      .then(function (r) { return r.json().then(function (d) { if (!r.ok) throw new Error(d.error || 'Request failed'); return d; }); })
      .then(render)
      .catch(function (e) { showError(e.message); })
      .then(function () { btn.disabled = false; btn.textContent = 'Analyze'; });
  };

  function render(d) {
    $('empty').hidden = true; $('out').hidden = false;
    $('score').textContent = d.score;
    gfg.style.strokeDashoffset = CIRC * (1 - d.score / 100);
    gfg.style.stroke = COL[d.level];
    var v = $('verdict'); v.textContent = d.verdict; v.className = 'verdict ' + d.level;
    $('mode').textContent = d.mode === 'ml+rules' ? 'Model + rule engine' : 'Rules only: the ML model is not trained yet (run train.py)';

    var fl = $('flags'); fl.textContent = '';
    if (!d.flags.length) fl.appendChild(el('li', null, 'No rule-based red flags found.'));
    d.flags.forEach(function (f) {
      var li = el('li', f.hard ? 'hard' : '');
      li.appendChild(el('b', null, f.label + (f.count > 1 ? ' (x' + f.count + ')' : '')));
      li.appendChild(el('span', null, f.reason));
      fl.appendChild(li);
    });
    var tp = $('tips'); tp.textContent = '';
    d.tips.forEach(function (t) { tp.appendChild(el('li', null, t)); });

    var hl = $('hl'); hl.textContent = '';
    d.segments.forEach(function (s) {
      if (!s.flag) { hl.appendChild(document.createTextNode(s.text)); return; }
      var m = el('mark', 'hl ' + s.flag.kind, s.text);
      m.title = s.flag.label + ': ' + s.flag.reason;
      hl.appendChild(m);
    });
    $('hlbox').hidden = false;
  }

  fetch('/api/model-info').then(function (r) { return r.json(); }).then(function (m) {
    $('modelinfo').textContent = m.trained
      ? 'Model: ' + (m.trained_on || 'trained') + (m.test ? ' · F1 ' + m.test.f1 + ' · ROC-AUC ' + m.test.roc_auc : '')
      : 'Model not trained: rules-only mode';
  }).catch(function () { $('modelinfo').textContent = ''; });
})();
