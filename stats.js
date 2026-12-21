/* NordicAV: integritetsvänlig statistik. Inga cookies, ingen IP-adress, ingen enhets-id, ingenting sparas hos besökaren.
   Skickar bara anonyma räknare till en GoatCounter-adress om STATS_URL är satt. Annars gör filen ingenting.
   Det som räknas: sidvisning, klick på en tillverkares källänk, val av tillverkare i filtret, sökträff på ett känt tillverkar- eller produktnamn.
   Fritext från sökrutan skickas ALDRIG. Min vy sparas bara i besökarens webbläsare och skickas inte. */
(function () {
  var STATS_URL = ''; /* t.ex. https://radar.goatcounter.com/count. Tomt = av. */
  if (!STATS_URL || navigator.doNotTrack === '1' || navigator.globalPrivacyControl) return;
  function ping(path, title) {
    try {
      var img = new Image();
      img.src = STATS_URL + '?p=' + encodeURIComponent(path) + '&t=' + encodeURIComponent(title || path) + '&rnd=' + Math.random().toString(36).slice(2, 6);
    } catch (e) {}
  }
  window.radarStat = function (kind, name) { ping('/h/' + kind + '/' + String(name).toLowerCase().replace(/[^a-z0-9åäö -]/g, '').slice(0, 40), kind + ': ' + name); };
  ping('/');
})();
