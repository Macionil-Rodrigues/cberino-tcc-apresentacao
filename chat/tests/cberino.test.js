import assert from "node:assert/strict";
import { test } from "node:test";
import {
  CBERINO_STATES,
  getCberinoState,
} from "../public/js/cberino.js";

const EXPECTED_STATES = [
  "idle",
  "thinking",
  "success",
  "confused",
  "sad",
  "positive",
  "negative",
  "surprised",
  "celebrating",
  "sleeping",
  "goodbye",
  "environment",
  "love",
  "proud",
];

test("todos os estados visuais estão centralizados", () => {
  assert.deepEqual(Object.keys(CBERINO_STATES), EXPECTED_STATES);

  for (const state of Object.values(CBERINO_STATES)) {
    assert.match(state.asset, /^\/assets\/cberino\/[a-z-]+\.png$/);
    assert.ok(state.announcement.length > 0);
  }
});

test("estado desconhecido usa idle sem escolha aleatória", () => {
  assert.equal(getCberinoState("desconhecido"), CBERINO_STATES.idle);
});
