// raw (non-standard) controller reports, as Linux/Firefox/old USB pads give them
import {norm} from '../src/input';import assert from 'assert';
const mk=(id:string,n:number,axes:number[],down:number[]=[])=>({id,index:0,mapping:'',axes,buttons:Array.from({length:n},(_,i)=>({pressed:down.includes(i),value:+down.includes(i),touched:false}))} as any as Gamepad);
const on=(g:Gamepad)=>norm(g).b.map((v,i)=>v?i:-1).filter(i=>i>=0);const N=9/7;
const hat=(v:number,d:number[]=[])=>mk('usb',12,[0,0,0,0,0,0,0,0,0,v].map((q,i)=>i===9?v:q),d);
assert.deepEqual(on(hat(N)),[]);assert.deepEqual(on(hat(0)),[],'unset hat is neutral');assert.deepEqual(on(hat(-1)),[12]);assert.deepEqual(on(hat(-1+2/7)),[12,15]);assert.deepEqual(on(hat(-1+4/7)),[15]);assert.deepEqual(on(hat(-1+8/7)),[13]);assert.deepEqual(on(hat(-1+12/7)),[14]);
assert.deepEqual(on(hat(N,[0])),[2]);assert.deepEqual(on(hat(N,[1])),[0]);assert.deepEqual(on(hat(N,[2])),[1]);assert.deepEqual(on(hat(N,[3])),[3]);
const lin=(a:number[])=>mk('trig',11,a);on(lin([0,0,-1,0,0,-1,0,0]));assert.deepEqual(on(lin([0,0,-1,0,0,-1,0,0])),[]);assert.deepEqual(on(lin([0,0,.9,0,0,-1,0,0])),[6]);assert.deepEqual(on(lin([0,0,-1,0,0,1,0,0])),[7]);assert.deepEqual(on(lin([0,0,-1,0,0,-1,-1,1])),[13,14]);assert.deepEqual(norm(lin([.5,-.5,-1,.7,-.7,-1,0,0])).a,[.5,-.5,.7,-.7]);
const std={...mk('x',17,[.1,.2,.3,.4],[0,7]),mapping:'standard'} as any;assert.deepEqual(on(std),[0,7]);assert.deepEqual(norm(std).a,[.1,.2,.3,.4]);console.log('raw controller reports: all 18 checks pass');
