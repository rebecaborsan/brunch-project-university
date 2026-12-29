(() => {
  const CHEIE = "brunch-cos";
  const pagina = document.querySelector("#cos-virtual");
  const formular = document.querySelector("#cumpara-cos");
  const tabel = pagina?.querySelector("tbody");
  const listare = pagina?.querySelector("[data-cos-listare]");
  const stare = pagina?.querySelector("[data-cos-stare]");
  const ordine = pagina?.querySelector("#ordine-cos");
  const ron = new Intl.NumberFormat("ro-RO", {style: "currency", currency: "RON"});
  let produse = [];
  let cheieComanda;
  let trimitere = false;
  let versiuneIncarcare = 0;

  function citeste() {
    try {
      const intrari = Object.entries(JSON.parse(localStorage.getItem(CHEIE) || "{}"));
      return Object.fromEntries(intrari.filter(([id, n]) =>
        /^[1-9][0-9]*$/.test(id) && Number.isSafeInteger(n) && n > 0));
    } catch {
      return {};
    }
  }

  function sincronizeaza(cos = citeste()) {
    document.querySelectorAll("[data-cos-produs]").forEach((zona) => {
      const n = cos[zona.dataset.cosProdus] || 0;
      const camp = zona.querySelector('input[type="number"]');
      const marca = zona.querySelector("[data-cos-marca]");
      const control = zona.querySelector("[data-cos-cantitate]");
      const adauga = zona.querySelector('[data-cos-actiune="adauga"]');
      zona.classList.toggle("in-cos", n > 0);
      if (camp && camp !== document.activeElement) camp.value = n;
      if (marca) marca.hidden = !n;
      if (control) control.hidden = !n;
      if (adauga) adauga.hidden = n > 0;
    });
  }

  function mesajZona(zona, mesaj) {
    const avertizare = zona.querySelector("[data-cos-eroare]");
    avertizare.textContent = mesaj;
    avertizare.hidden = !mesaj;
  }

  function deseneazaCos(cos = citeste()) {
    const afisate = produse.filter((p) => cos[p.id]);
    afisate.sort((a, b) => (ordine.value === "pret" ? a.pret - b.pret : 0) || a.nume.localeCompare(b.nume, "ro"));
    const randuri = new Map(Array.from(tabel.rows, (rand) => [Number(rand.dataset.cosProdus), rand]));
    let numar = 0;
    let total = 0;
    for (const produs of afisate) {
      const n = cos[produs.id];
      const rand = randuri.get(produs.id) || pagina.querySelector("template").content.firstElementChild.cloneNode(true);
      randuri.delete(produs.id);
      rand.dataset.cosProdus = produs.id;
      rand.dataset.stoc = produs.stoc;
      const link = rand.querySelector("a");
      link.textContent = produs.nume;
      link.href = produs.url;
      const input = rand.querySelector("input");
      input.setAttribute("aria-label", `Cantitate pentru ${produs.nume}`);
      rand.querySelector("[data-cos-pret]").textContent = ron.format(produs.pret / 100);
      rand.querySelector("[data-cos-subtotal]").textContent = ron.format(produs.pret * n / 100);
      mesajZona(rand, n > produs.stoc ? `Stoc disponibil: ${produs.stoc}. Actualizează cantitatea.` : "");
      tabel.append(rand);
      numar += n;
      total += produs.pret * n;
    }
    randuri.forEach((rand) => rand.remove());
    pagina.querySelector("[data-cos-numar]").textContent = numar;
    pagina.querySelector("[data-cos-total]").textContent = ron.format(total / 100);
    listare.hidden = !afisate.length;
    sincronizeaza(cos);
  }

  async function incarcaCos() {
    const versiune = ++versiuneIncarcare;
    const cos = citeste();
    const iduri = Object.keys(cos);
    if (!iduri.length) {
      produse = [];
      deseneazaCos(cos);
      stare.textContent = "Coșul este gol.";
      return;
    }
    const url = new URL(pagina.dataset.articole, location.href);
    iduri.forEach((id) => url.searchParams.append("id", id));
    try {
      const raspuns = await fetch(url);
      if (!raspuns.ok) throw new Error();
      const date = await raspuns.json();
      if (versiune !== versiuneIncarcare) return;
      produse = date.produse;
      const lipsa = iduri.length - produse.length;
      if (lipsa) {
        const existente = new Set(produse.map((p) => String(p.id)));
        iduri.filter((id) => !existente.has(id)).forEach((id) => delete cos[id]);
        localStorage.setItem(CHEIE, JSON.stringify(cos));
      }
      deseneazaCos(cos);
      stare.textContent = lipsa ? "Produsele scoase din catalog au fost eliminate din coș." : "";
    } catch {
      if (versiune === versiuneIncarcare) stare.textContent = "Coșul nu a putut fi încărcat.";
    }
  }

  function seteaza(zona, n) {
    if (trimitere) return;
    const id = zona.dataset.cosProdus;
    const stoc = Number(zona.dataset.stoc);
    const cos = citeste();
    if (!Number.isSafeInteger(n) || n < 0 || (n > stoc && n >= (cos[id] || 0))) {
      mesajZona(zona, `Introdu o cantitate între 0 și ${stoc}.`);
      const camp = zona.querySelector("input");
      if (camp) camp.value = cos[id] || 0;
      return;
    }
    if (n) cos[id] = n;
    else delete cos[id];
    try {
      localStorage.setItem(CHEIE, JSON.stringify(cos));
    } catch {
      mesajZona(zona, "Browserul nu a putut salva coșul.");
      return;
    }
    cheieComanda = undefined;
    mesajZona(zona, "");
    if (pagina) {
      deseneazaCos(cos);
      stare.textContent = Object.keys(cos).length ? "" : "Coșul este gol.";
    } else {
      sincronizeaza(cos);
      const urmator = zona.querySelector('[data-cos-actiune="plus"]');
      const adauga = zona.querySelector('[data-cos-actiune="adauga"]');
      if (n === 1 && adauga?.hidden && document.activeElement === document.body) urmator?.focus();
    }
  }

  document.addEventListener("click", (event) => {
    const buton = event.target.closest("[data-cos-actiune]");
    if (!buton) return;
    const zona = buton.closest("[data-cos-produs]");
    const n = citeste()[zona.dataset.cosProdus] || 0;
    const actiune = buton.dataset.cosActiune;
    seteaza(zona, actiune === "sterge" ? 0 : actiune === "minus" ? Math.max(0, n - 1) : n + 1);
  });

  document.addEventListener("change", (event) => {
    const camp = event.target;
    if (!camp.matches('[data-cos-produs] input[type="number"]')) return;
    const zona = camp.closest("[data-cos-produs]");
    seteaza(zona, camp.valueAsNumber);
  });

  if (pagina) {
    ordine.addEventListener("change", () => deseneazaCos());
    incarcaCos();
  }
  window.addEventListener("storage", (event) => {
    if (event.key !== CHEIE && event.key !== null) return;
    cheieComanda = undefined;
    sincronizeaza();
    if (pagina) incarcaCos();
  });
  sincronizeaza();

  formular?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (trimitere) return;
    const cos = citeste();
    if (!Object.keys(cos).length) return;
    cheieComanda ??= crypto.randomUUID();
    trimitere = true;
    const buton = formular.querySelector("button");
    buton.disabled = true;
    stare.textContent = "Se înregistrează comanda…";
    try {
      const raspuns = await fetch(formular.action, {
        method: "POST",
        headers: {"Content-Type": "application/json", "X-CSRFToken": formular.elements.csrfmiddlewaretoken.value},
        body: JSON.stringify({cheie: cheieComanda, produse: cos}),
      });
      const date = await raspuns.json();
      if (!raspuns.ok) {
        if (raspuns.status === 409) await incarcaCos();
        throw new Error(date.eroare);
      }
      // Pastreaza eventualele produse adaugate intre timp in alt tab.
      const ramas = citeste();
      for (const [id, n] of Object.entries(cos)) {
        const diferenta = (ramas[id] || 0) - n;
        if (diferenta > 0) ramas[id] = diferenta;
        else delete ramas[id];
      }
      localStorage.setItem(CHEIE, JSON.stringify(ramas));
      cheieComanda = undefined;
      if (Object.keys(ramas).length) await incarcaCos();
      else deseneazaCos({});
      stare.textContent = date.factura_trimisa
        ? `Comanda #${date.comanda} a fost înregistrată. Factura a fost trimisă pe e-mail.`
        : `Comanda #${date.comanda} a fost înregistrată. Factura este în curs de trimitere.`;
    } catch (eroare) {
      stare.textContent = eroare instanceof SyntaxError
        ? "Serverul nu a putut prelua comanda."
        : (eroare.message || "Comanda nu a putut fi trimisă.");
    } finally {
      trimitere = false;
      buton.disabled = false;
    }
  });
})();
