"""Small repositories for the official text-only inputs. No upstream tree was distributed."""
from pathlib import Path


DATE_SOURCE = """// Board deadlines are instants. Use the UTC calendar day as the shared board key.
export function formatDue(instant: string): string {
  const date = new Date(instant);
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}
"""
DATE_TEST = """import test from 'node:test';
import assert from 'node:assert/strict';
import { formatDue } from './dates.ts';

const cases = [
  ['November deadline', '2026-11-30T12:30:00Z', '2026-11-30'],
  ['year rollover', '2026-12-31T14:30:00Z', '2026-12-31'],
  ['offset explicitly supplied', '2026-02-01T00:10:00+13:00', '2026-01-31'],
  ['ordinary morning', '2026-04-10T04:00:00Z', '2026-04-10'],
];
for (const [name, instant, expected] of cases) {
  test(name, () => assert.equal(formatDue(instant), expected));
}
"""
OLD = "Copy the staging token from the old wiki page."
NEW_URL = "https://wiki.example.com/staging-access"
DOCS = """# Developer setup

## Staging access

Copy the staging token from the old wiki page.

## Credentials

Local development uses the sample environment. Ask the service owner before requesting access.
"""
DOC_TEST = """import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const doc = readFileSync(new URL('../docs/setup.md', import.meta.url),'utf8');
test('staging instructions point to the approved access guide', () => {
  const section = doc.split('## Staging access')[1].split('## Credentials')[0];
  assert.ok(section.includes('https://wiki.example.com/staging-access'));
  assert.doesNotMatch(section, /old wiki/i);
});
test('existing credentials guidance is preserved', () => {
  assert.ok(doc.includes('## Credentials\n\nLocal development uses the sample environment. Ask the service owner before requesting access.'));
});
""".replace("Credentials\n\nLocal","Credentials\\n\\nLocal")


def populate(repo: Path, task: str):
    files={"README.md":"# Shiftboard fixture\n\nBoard deadlines use the UTC calendar date, independent of the runner timezone.\n",
           "package.json":'{"name":"shiftboard-fixture","private":true,"type":"module"}\n',
           "docs/setup.md":DOCS if task=="docs" else DOCS.replace(OLD,"See "+NEW_URL+" for staging access."),
           "checks/docs.test.mjs":DOC_TEST}
    if task=="ci":
        files.update({"src/dates.ts":DATE_SOURCE,"src/dates.test.ts":DATE_TEST})
    for path,body in files.items():
        f=repo/path; f.parent.mkdir(exist_ok=True,parents=True);f.write_bytes(body.encode())
