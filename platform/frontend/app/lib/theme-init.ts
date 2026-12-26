// Inline script injected before first paint to apply saved theme without flash.
export const themeInitScript = `(function(){var t=localStorage.getItem('theme');if(t==='light')document.documentElement.classList.add('light');})();`;
