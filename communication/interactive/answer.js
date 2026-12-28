// Asks the tools without a browser, so tools.py can compare their answers with the ones of the API:
//
//   quarto run interactive/answer.js questions.json

import { answer } from "./break_request.js";
import { Model } from "./model.js";

const { tool, data, questions } = JSON.parse(await Deno.readTextFile(Deno.args[0]));
const model = tool === "ask_model" && new Model(data);
const answers = questions.map(
  (question) => (model ? model.look(question) : answer(data, question)),
);
console.log(JSON.stringify(answers));
