document.querySelector('.menu-button')?.addEventListener('click', function () {
  const open = document.body.classList.toggle('nav-open');
  this.setAttribute('aria-expanded', String(open));
});
document.querySelector('.print-button')?.addEventListener('click', () => window.print());
