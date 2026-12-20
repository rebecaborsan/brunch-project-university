const formular = document.querySelector("#contact");
const tip = document.querySelector("#id_tip");
const departament = document.querySelector("#id_departament");
const optiuni = JSON.parse(document.querySelector("#departamente-dupa-tip").textContent);
const cnp = document.querySelector("#id_cnp");
const acord = document.querySelector("#id_acord");
const imagini = [1, 2, 3].map(i => document.querySelector("#id_imagine_" + i));
const tipInitial = tip.value;
const departamentInitial = departament.value;

function actualizeazaDepartamente(valoare = "") {
  departament.replaceChildren(new Option("Neselectat", ""));
  for (const optiune of optiuni[tip.value] || []) {
    departament.add(new Option(optiune.nume, optiune.id));
  }
  departament.value = valoare;
}

function actualizeazaFormularul() {
  const cifre = (cnp.value.match(/[0-9]/g) || []).length;
  document.querySelector("#contor-cnp").textContent = cifre + "/13 cifre";
  let anterior = true;
  for (const input of imagini) {
    const rand = input.closest("div");
    rand.hidden = !anterior && !rand.querySelector(".errorlist");
    if (rand.hidden) input.value = "";
    anterior = anterior && input.files.length > 0;
  }
  document.querySelector("#maxim-imagini").hidden = !anterior;
  document.querySelector("#trimite-contact").disabled = !acord.checked;
}

tip.addEventListener("change", () => actualizeazaDepartamente());
formular.addEventListener("input", actualizeazaFormularul);
formular.addEventListener("change", actualizeazaFormularul);
formular.addEventListener("reset", () => setTimeout(() => {
  tip.value = tipInitial;
  actualizeazaDepartamente(departamentInitial);
  actualizeazaFormularul();
}, 0));
actualizeazaDepartamente(departamentInitial);
actualizeazaFormularul();
