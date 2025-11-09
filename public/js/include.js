// public/js/include.js (FINAL & CORRECTED)
function includeHTML() {
  var z, i, elmnt, file, xhttp;
  z = document.getElementsByTagName("*");
  for (i = 0; i < z.length; i++) {
    elmnt = z[i];
    file = elmnt.getAttribute("w3-include-html");
    if (file) {
      xhttp = new XMLHttpRequest();
      xhttp.onreadystatechange = function() {
        if (this.readyState == 4) {
          if (this.status == 200) {
            elmnt.innerHTML = this.responseText;
            elmnt.removeAttribute("w3-include-html");
            includeHTML(); // Recurse
            
            // CRITICAL FIX: Call updateNav once the header is injected
            // This ensures the header elements are visible when updateNav runs
            if (file.includes('header.html') && typeof updateNav === 'function') {
                updateNav();
            }
          }
          if (this.status == 404) {
            elmnt.innerHTML = "Page not found.";
          }
        }
      }
      // ADD ?v=... TO PREVENT CACHING
      xhttp.open("GET", file + "?v=" + new Date().getTime(), true);
      xhttp.send();
      return;
    }
  }
}

// RUN ON LOAD
document.addEventListener("DOMContentLoaded", includeHTML);