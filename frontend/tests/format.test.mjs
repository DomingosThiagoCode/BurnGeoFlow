import test from "node:test";
import assert from "node:assert/strict";
import { numero, nomeDia, formatarNumero, duracaoObservada } from "../src/utils/format.ts";

test("leitor não transforma ausência de dado em zero", () => {
  assert.equal(numero({ area: "" }, "area"), null);
  assert.equal(numero({ area: null }, "area"), null);
  assert.equal(numero({ area: "NaN" }, "area"), null);
  assert.equal(numero({ area: "0" }, "area"), 0);
  assert.equal(numero({ area: "107.824" }, "area"), 107.824);
});

test("formatador local respeita datas e casas decimais", () => {
  assert.equal(nomeDia("2020-09-11"), "11/09/2020");
  assert.equal(formatarNumero(null), "N/D");
  assert.equal(formatarNumero(1234.5, 1), "1.234,5");
});

test("duração em dias corridos inclui as duas datas e as lacunas", () => {
  assert.equal(duracaoObservada("2020-09-10", "2020-09-10"), 1);
  assert.equal(duracaoObservada("2020-08-09", "2020-10-09"), 62);
  assert.equal(duracaoObservada("2020-02-28", "2020-03-01"), 3);
  assert.equal(duracaoObservada("2020-09-12", "2020-09-10"), null);
  assert.equal(duracaoObservada("2020-02-30", "2020-03-02"), null);
  assert.equal(duracaoObservada(null, "2020-09-10"), null);
});
