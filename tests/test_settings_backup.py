"""Exercise the backup's replacement writes when browser storage runs out halfway."""

import subprocess
import unittest

from tools._shared.catalog import ROOT


class SettingsBackupTests(unittest.TestCase):
    def test_failed_restore_rolls_back_and_can_be_retried(self):
        subprocess.run(
            [
                "node",
                "-e",
                """
            const assert = require('node:assert/strict');
            const fs = require('node:fs');
            const vm = require('node:vm');
            function storage(existing) {
              const data = new Map(existing);
              return {data, getItem:key => data.get(key) ?? null, removeItem:key => data.delete(key),
                setItem(key,value) {
                  if (key === this.failOn) throw Error('Quota exceeded');
                  data.set(key,value);
                }};
            }
            const localStorage = storage([['theme','dark'],['collection','old']]);
            const sessionStorage = storage([['draft','pending']]);
            const keys = Object.fromEntries('collection mapping excluded sets theme palette draft table restored'.split(' ').map(k=>[k,k]));
            const ctx = vm.createContext({localStorage,sessionStorage,MapperState:{keys}});
            vm.runInContext(fs.readFileSync('web/settings-backup.js','utf8'),ctx,{filename:fs.realpathSync('web/settings-backup.js')});
            const plan = {collection:{ids:[],order:'individual'},mapping:{picks:{}},excluded:['one'],
                          sets:{active:'All systems',custom:[]},theme:'light',palette:'plum',draft:null,views:{table:{view:'matrix'}}};
            sessionStorage.failOn = 'table';
            assert.throws(()=>ctx.restoreSettings(plan),/Quota exceeded/);
            assert.deepEqual([...localStorage.data],[['theme','dark'],['collection','old']]);
            assert.deepEqual([...sessionStorage.data],[['draft','pending']]);
            delete sessionStorage.failOn;
            ctx.restoreSettings(plan);
            assert.equal(localStorage.getItem('theme'),'light');
            assert.equal(localStorage.getItem('palette'),'plum');
            assert.equal(sessionStorage.getItem('draft'),null);
            assert.equal(JSON.parse(sessionStorage.getItem('table')).view,'matrix');
        """,
            ],
            cwd=ROOT,
            check=True,
        )
