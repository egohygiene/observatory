// Execute the portable classic script with no DOM, network, clock or host casing.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const root = new URL("../../", import.meta.url);
const vectors = JSON.parse(readFileSync(new URL("fixtures/search-field-attribution/v1.json", root)));
// An optional exact copy allows offline qualification of a consumer's pinned bytes.
const contract = process.argv[2] || fileURLToPath(new URL("contracts/search-fields.v1.js", root));
const context = vm.createContext({});
vm.runInContext(`
    globalThis.Date = class {
        constructor() { throw new Error("clock used"); }
        static now() { throw new Error("clock used"); }
    };
    String.prototype.toLowerCase = () => { throw new Error("host casing used"); };
`, context);
vm.runInContext(readFileSync(contract, "utf8"), context, { timeout: 1000 });
const api = context.EgoHygieneSearchFieldsV1;
assert.deepEqual(Object.keys(api).sort(), ["matchRecord", "normalizeQuery", "validateRecord"]);
// Native casing must not change Unicode-14 results on a newer JS runtime.
const plain = (value) => JSON.parse(JSON.stringify(value));
let queries = 0;
for (const example of vectors.cases) {
    const record = structuredClone(example.record);
    const before = structuredClone(record);
    assert.equal(api.validateRecord(record), record, example.name);
    for (const query of example.queries) {
        assert.equal(api.normalizeQuery(query.query), query.normalized, example.name);
        assert.deepEqual(plain(api.matchRecord(record, query.query)), query.expected, `${example.name}: ${query.query}`);
        queries += 1;
    }
    assert.deepEqual(record, before, `${example.name}: input changed`);
}
for (const example of vectors.invalid) {
    const record = structuredClone(vectors.cases[0].record);
    let container = record;
    for (const part of example.path.slice(0, -1)) container = container[part];
    const part = example.path.at(-1);
    if (example.delete) {
        if (Array.isArray(container)) container.splice(part, 1);
        else delete container[part];
    } else container[part] = structuredClone(example.value);
    for (const operation of [() => api.validateRecord(record), () => api.matchRecord(record, "review")]) {
        assert.throws(operation, (error) => {
            assert.equal(error.name, "TypeError", example.name);
            assert.ok(!error.message.includes("PRIVATE-SENTINEL"), example.name);
            assert.ok(!error.message.includes("egohygiene/observatory"), example.name);
            return true;
        }, example.name);
    }
}
for (const query of [null, 1, [], {}, "\ud800", "\udfff"]) {
    assert.throws(() => api.matchRecord(vectors.cases[0].record, query));
}
console.log(`verified ${vectors.cases.length} Search records, ${queries} matches, ${vectors.invalid.length} invalid records and 6 invalid queries in the portable JavaScript contract`);
