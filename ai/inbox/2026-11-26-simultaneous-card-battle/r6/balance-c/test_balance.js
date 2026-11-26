'use strict';
const assert=require('node:assert/strict'),C=require('./r6_core'),cat=require('./catalog.json'),cfg=require('./settings.json'),G=C.create(cat,cfg);
const caps=cfg.events.map(e=>e.cap).filter(Boolean),opponents=['umc','samsung','chartered','globalfoundries','smic','intel_foundry'];let n=0;
for(const stage of [[],['node'],caps])for(const d of Object.keys(cfg.difficulty))for(const opponent of opponents)for(let seed=301;seed<=320;seed++){
 const s=G.start({...G.init(seed),caps:stage},d,opponent),b=s.battle,a=b.aiCards;
 assert.equal(a.length,cfg.difficulty[d].deck);assert.equal(b.handR.length,cfg.difficulty[d].hand);assert.equal(new Set(a.map(c=>c.id)).size,a.length);assert.equal(new Set(a.map(c=>c.stance)).size,3);assert(a.every(c=>G.eligible(c,s)));assert(a.filter(c=>c.stars===4).length<=({easy:0,normal:1,hard:2}[d]));assert(a.filter(c=>c.stars===5).length<=(d==='hard'&&stage.includes('packaging')?1:0));
 const before=JSON.stringify(s);for(const id of [...b.handP,null]){const q=G.play(s,id);assert.equal(q.battle.last.r,b.rivalLock);assert.equal(q.battleRng,s.battleRng);assert.equal(q.drawRng,s.drawRng);assert.throws(()=>G.play(q,id))}assert.equal(JSON.stringify(s),before);assert.deepEqual(s,G.start({...G.init(seed),caps:stage},d,opponent));n++;
}
console.log('PASS',n,'stage/difficulty/opponent/seed contexts; quotas, eligibility, locks, immutability, replay');
