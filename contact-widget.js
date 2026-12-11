(() => {
  if (window.__giganetContactWidgetLoaded) return;
  window.__giganetContactWidgetLoaded = true;
  const style = document.createElement('style');
  style.textContent = '#giganet-contact-root{position:fixed;z-index:99999;bottom:18px;left:18px;direction:rtl;font-family:inherit}#giganet-contact-toggle{border:0;border-radius:999px;padding:13px 18px;background:linear-gradient(135deg,#06b6d4,#2563eb);color:#fff;font-weight:800;font-size:14px;box-shadow:0 10px 30px #0005;cursor:pointer}#giganet-contact-panel{display:none;position:absolute;left:0;bottom:62px;width:min(340px,calc(100vw - 36px));max-height:75vh;overflow:auto;background:#071426;color:#eef8ff;border:1px solid #28c8e855;border-radius:20px;padding:16px;box-shadow:0 18px 55px #0008}#giganet-contact-panel.open{display:block}.gn-contact-head{font-size:16px;font-weight:900;margin:0 0 5px}.gn-contact-sub{font-size:12px;color:#a9c1d6;margin:0 0 14px}.gn-person{border:1px solid #7dd3fc35;background:#10243a;border-radius:15px;padding:12px;margin-top:10px}.gn-person-name{font-weight:900;font-size:15px;margin-bottom:5px}.gn-person-phone{display:block;color:#a5f3fc;text-decoration:none;font-weight:800;direction:ltr;text-align:right;margin-bottom:10px}.gn-actions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}.gn-actions a{display:flex;align-items:center;justify-content:center;gap:5px;padding:9px 5px;border-radius:10px;background:#173650;color:#e9faff;text-decoration:none;font-size:12px;font-weight:700;border:1px solid #67e8f955}.gn-actions a:hover{background:#075985}@media(max-width:480px){#giganet-contact-root{bottom:12px;left:12px}#giganet-contact-toggle{padding:12px 15px}}';
  document.head.appendChild(style);
  const root = document.createElement('div');
  root.id = 'giganet-contact-root';
  root.innerHTML = '<section id="giganet-contact-panel" aria-label="راه‌های ارتباط با GIGANET"><h3 class="gn-contact-head">ارتباط با GIGANET</h3><p class="gn-contact-sub">مشاوره و ثبت درخواست؛ انتخاب مسئول و راه ارتباطی با شماست.</p><article class="gn-person"><div class="gn-person-name">دحیماوی</div><a class="gn-person-phone" href="tel:09398156811">09398156811</a><div class="gn-actions"><a href="tel:09398156811">☎ تماس مستقیم</a><a href="https://wa.me/989398156811" target="_blank" rel="noopener">◉ واتساپ</a><a href="https://rubika.ir/Giganet_Cofeenet" target="_blank" rel="noopener">● روبیکا</a><a href="https://eitaa.com/Giganet_Cofeenet6811" target="_blank" rel="noopener">➤ ایتا</a></div></article><article class="gn-person"><div class="gn-person-name">نیسی</div><a class="gn-person-phone" href="tel:09028616359">09028616359</a><div class="gn-actions"><a href="tel:09028616359">☎ تماس مستقیم</a><a href="https://wa.me/989028616359" target="_blank" rel="noopener">◉ واتساپ</a><a href="https://rubika.ir/hossein_neisi1" target="_blank" rel="noopener">● روبیکا</a></div></article></section><button id="giganet-contact-toggle" type="button" aria-expanded="false">✆ مشاوره و ثبت درخواست</button>';
  document.body.appendChild(root);
  const toggle = root.querySelector('#giganet-contact-toggle');
  const panel = root.querySelector('#giganet-contact-panel');
  toggle.addEventListener('click', () => {
    const open = panel.classList.toggle('open');
    toggle.setAttribute('aria-expanded', String(open));
    toggle.textContent = open ? '✕ بستن پنجره ارتباط' : '✆ مشاوره و ثبت درخواست';
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      panel.classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
      toggle.textContent = '✆ مشاوره و ثبت درخواست';
    }
  });
})();