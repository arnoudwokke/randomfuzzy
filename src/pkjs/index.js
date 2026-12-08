// The settings page: how often the style changes, or pick one and how long it stays.
var styles = require('./styles');
var page = require('./page');

function stored() {
  try {
    return JSON.parse(localStorage.getItem('choice')) || {};
  } catch (e) {
    return {};
  }
}

Pebble.addEventListener('showConfiguration', function () {
  Pebble.openURL('data:text/html;charset=utf-8,' + encodeURIComponent(page(styles, stored())));
});

Pebble.addEventListener('webviewclosed', function (e) {
  if (!e || !e.response) {
    return;
  }
  var choice;
  try {
    choice = JSON.parse(decodeURIComponent(e.response));
  } catch (err) {
    return;
  }
  localStorage.setItem('choice', JSON.stringify(choice));
  Pebble.sendAppMessage({STYLE: choice.style, HOURS: choice.hours, INTERVAL: choice.interval}, function () {},
    function () {
      console.log('Instelling niet verstuurd');
    });
});
