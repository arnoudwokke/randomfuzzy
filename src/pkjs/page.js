// Builds the settings page. `chosen` is what was saved last:
// {style, hours, interval}.
var HOURS = [1, 2, 3, 4, 6, 8, 12, 24, 0];
var INTERVALS = [2, 5, 10, 15, 30, 60, 120, 180, 240, 360, 480, 720, 1440];  // minutes

module.exports = function (styles, chosen) {
  var style = typeof chosen.style === 'number' ? chosen.style : -1;
  var hours = typeof chosen.hours === 'number' ? chosen.hours : 3;

  var interval = typeof chosen.interval === 'number' ? chosen.interval : 2;
  var intervals = INTERVALS.map(function (m) {
    var text = m < 60 ? m + ' minuten' : (m / 60) + ' uur';
    return '<option value="' + m + '"' + (m === interval ? ' selected' : '') + '>' + text +
      '</option>';
  }).join('');

  function card(value, name, picture) {
    return '<label><input type="radio" name="style" value="' + value + '"' +
      (value === style ? ' checked' : '') + '><span>' +
      (picture ? '<img src="data:image/png;base64,' + picture + '">' : '') +
      name + '</span></label>';
  }

  var cards = styles.names.map(function (name, i) {
    return card(i, name, styles.pictures[i]);
  }).join('');
  var options = HOURS.map(function (h) {
    var text = h === 0 ? 'Altijd' : h + ' uur';
    return '<option value="' + h + '"' + (h === hours ? ' selected' : '') + '>' + text +
      '</option>';
  }).join('');

  return '<!DOCTYPE html><html lang="nl"><head><meta charset="utf-8">' +
    '<meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<title>Random Fuzzy</title><style>' +
    'body{margin:0;padding:12px 12px 90px;background:#111;color:#fff;font:16px sans-serif}' +
    'h1{font-size:22px}select{font-size:18px;width:100%;padding:8px}' +
    '.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:8px}' +
    'input{position:absolute;opacity:0}' +
    'span{display:block;border:3px solid #333;border-radius:8px;text-align:center;' +
    'font-size:13px;padding:4px 2px}' +
    'img{display:block;width:100%;image-rendering:pixelated}' +
    'input:checked+span{border-color:#ff9d00;background:#332400}' +
    '.auto span{padding:14px;font-size:16px}' +
    'button{position:fixed;left:12px;right:12px;bottom:12px;padding:16px;font-size:18px;' +
    'border:0;border-radius:8px;background:#ff9d00;color:#000}' +
    '</style></head><body><h1>Random Fuzzy</h1>' +
    '<p>Automatisch wisselen elke</p><select id="interval">' + intervals +
    '</select><p>Een gekozen stijl blijft staan</p><select id="hours">' + options +
    '</select><p class="auto">' + card(-1, 'Automatisch wisselen') +
    '</p><div class="grid">' + cards + '</div><button id="save">Opslaan</button><script>' +
    'document.getElementById("save").onclick=function(){' +
    'var s=document.querySelector("input[name=style]:checked");' +
    'var c={style:s?Number(s.value):-1,hours:Number(document.getElementById("hours").value),' +
    'interval:Number(document.getElementById("interval").value)};' +
    'location.href="pebblejs://close#"+encodeURIComponent(JSON.stringify(c));};' +
    '</script></body></html>';
};
