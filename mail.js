// Bygger kontaktadressen i webbläsaren så att enkla adressrobotar inte hittar den i HTML-koden.
(function(){document.querySelectorAll('.mail').forEach(function(e){var a=e.getAttribute('data-u')+'\u0040'+e.getAttribute('data-d');var l=document.createElement('a');l.href='mailto:'+a;l.textContent=a;e.textContent='';e.appendChild(l)})})();
