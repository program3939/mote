var e=class extends Error{constructor(e,t){super(e?`line ${e}: ${t}`:t),this.ln=e,this.short=t}};const t=(e,t=[],n=0)=>({k:e,a:t,ln:n,rec:null}),n=new Set(`sum prod max min count any all argmax argmin sort`.split(` `)),r=new Set(`for while if elif else in and or not return break continue struct use nil global pass sum prod max min count any all argmax argmin`.split(` `)),i=new Set(`len sqrt abs int float str floor ceil chr sort rev ones exp log sin cos tan atan put pop keys vals copy trim upper lower read exit bytes clear bits tally`.split(` `)),a=new Set(`u8 u16 i32 u32 i64 f32 f64`.split(` `)),o=/([ \t]+|#[^\n]*)|(0x[0-9a-fA-F_]+|0b[01_]+|(?:\d[\d_]*\.(?![.A-Za-z_])\d*|\.\d+|\d[\d_]*)(?:[eE][+-]?\d+)?)|([A-Za-z_]\w*)|'((?:\\.|[^'\\]))'|(\*\*=|\*\*|\/\/=|\/\/|\.\.=|\.\.|==|!=|<=|>=|<<=|>>=|>>>|<<|>>|[-+*/%&|^]=|[-+*/%&|^~<>=()[\]{},:;?.])/y,s={n:`
`,t:`	`,r:`\r`,0:`\0`,e:`\x1B`};var c=class{constructor(e){this.v=e}};const l=e=>Number.isInteger(e)?new c(e):e,u=e=>{e=BigInt.asIntN(64,e);let t=Number(e);return Number.isSafeInteger(t)?t:e},d=e=>{let t=``;for(let n of new TextEncoder().encode(e))t+=String.fromCharCode(n);return t},f=e=>{let t=new Uint8Array(e.length);for(let n=0;n<e.length;n++)t[n]=e.charCodeAt(n);return new TextDecoder().decode(t)};function p(e){let t=``;for(let n=0;n<e.length;n++){let r=e[n];r===`\\`&&((r=e[++n])===`x`?(r=String.fromCharCode(parseInt(e.slice(n+1,n+3),16)),n+=2):r=Object.hasOwn(s,r)?s[r]:r),t+=r}return t}function m(t){let n=[],i=[0],a=0;for(t.split(`
`).forEach((t,s)=>{let c=s+1,d=t.replace(/^[ \t]+/,``);if(!d||d[0]===`#`)return;if(!a){let r=t.replace(/\t/g,`        `),a=r.length-r.trimStart().length;for(a>i.at(-1)&&(i.push(a),n.push([`INDENT`,null,c,0]));a<i.at(-1);)i.pop(),n.push([`DEDENT`,null,c,0]);if(a!==i.at(-1))throw new e(c,`inconsistent indentation`)}let m=0;for(;m<t.length;){let i=m>0&&` 	`.includes(t[m-1]);if(t[m]===`"`){let r=m+1,a=0;for(;;){if(r>=t.length)throw new e(c,`unclosed string`+(a?` (write {{ for a literal brace)`:``));let n=t[r];if(n===`\\`)r+=2;else if((n===`{`||n===`}`)&&t[r+1]===n&&!a)r+=2;else{if(n===`{`)a++;else if(n===`}`)a-=a>0;else if(n===`"`){if(!a)break;for(r++;r<t.length&&t[r]!==`"`;)r+=1+(t[r]===`\\`)}r++}}n.push([`str`,t.slice(m+1,r),c,i]),m=r+1;continue}o.lastIndex=m;let s=o.exec(t);if(!s)throw new e(c,`unexpected character '${f(t[m])}'`);if(m=o.lastIndex,s[1]===void 0){if(s[2]!==void 0){let e=s[2].replace(/_/g,``),t;t=/^0[xb]/.test(e)?u(BigInt(e)):e.includes(`.`)?l(+e):/e/i.test(e)?+e<2**63&&Number.isInteger(+e)?u(BigInt(+e)):l(+e):u(BigInt(e)),n.push([`num`,t,c,i])}else s[4]===void 0?s[3]===void 0?(`([{`.includes(s[5])&&a++,`)]}`.includes(s[5])&&a--,n.push([`op`,s[5],c,i])):n.push([r.has(s[3])?`kw`:`id`,s[3],c,i]):n.push([`num`,p(s[4]).charCodeAt(0),c,i])}}a<=0&&(a=0,n.push([`NL`,null,c,0]))});i.length>1;)i.pop(),n.push([`DEDENT`,null,0,0]);return n.push([`EOF`,null,0,0]),n}const h=[[`or`],[`and`],null,[`==`,`!=`,`<`,`<=`,`>`,`>=`,`in`],[`|`],[`^`],[`&`],[`<<`,`>>`,`>>>`],[`+`,`-`],[`*`,`/`,`//`,`%`]];function*g(e){if(Array.isArray(e))for(let t of e)yield*g(t);else if(e&&e.k){yield e;for(let t of e.a)t&&typeof t==`object`&&(yield*g(t))}}var ee=class r{constructor(e,t,n){this.t=m(e),this.p=0,this.mods=t,this.funcs=n?.funcs??/* @__PURE__ */ new Map,this.structs=n?.structs??/* @__PURE__ */ new Map,this.used=n?.used??/* @__PURE__ */ new Set,this.uid=n?.uid??[0],this.scope=/* @__PURE__ */ new Map,this.quantlocal=null,this.assigned=/* @__PURE__ */ new Set,this.fn=null,this.gpre=/* @__PURE__ */ new Set,this.fnames=/* @__PURE__ */ new Set,this.header=!1,this.level=0}err(t){let[,n,r]=this.t[this.p];throw new e(r||this.t[Math.max(0,this.p-1)][2],t+(n==null?``:`, found '${typeof n==`string`?f(n):n instanceof c?n.v:n}'`))}pk(e=0){return this.t[Math.min(this.p+e,this.t.length-1)]}at(e,t=0){let n=this.pk(t);return(n[0]===`op`||n[0]===`kw`)&&n[1]===e}eat(e){return this.at(e)?(this.p++,!0):!1}need(e){this.eat(e)||this.err(`expected '${e}'`)}isid(e=0){return this.pk(e)[0]===`id`}ident(){return this.isid()||this.err(`expected a name`),this.t[this.p++][1]}ln(){return this.pk()[2]}fresh(e){return`${e}.${++this.uid[0]}`}isop(e,t){let n=this.t[e];return n&&n[0]===`op`&&n[1]===t}program(){let e=[],t=this.t;for(let e=0;e<t.length-1;e++)t[e][0]===`id`&&this.isop(e+1,`(`)&&(!e||t[e-1][0]===`NL`||t[e-1][0]===`DEDENT`)&&this.fnat(e)&&this.fnames.add(t[e][1]),t[e][0]===`kw`&&t[e][1]===`struct`&&!this.structs.has(t[e+1][1])&&this.structs.set(t[e+1][1],null);for(;this.pk()[0]!==`EOF`;)this.line(e);return e}line(e){for(;this.put(e,this.stmt()),this.eat(`;`)&&this.pk()[0]!==`NL`;);this.pk()[0]===`NL`?this.p++:![`DEDENT`,`EOF`].includes(this.pk()[0])&&![`DEDENT`,`NL`].includes(this.t[this.p-1][0])&&this.err(`syntax error`)}put(e,t){Array.isArray(t)?e.push(...t):t&&e.push(t)}suite(){let e=[];if(this.pk()[0]===`NL`){for(this.p++,this.pk()[0]!==`INDENT`&&this.err(`expected an indented block`),this.p++;this.pk()[0]!==`DEDENT`;)this.pk()[0]===`EOF`&&this.err(`syntax error`),this.line(e);return this.p++,e}for(;;)if(this.put(e,this.stmt()),this.at(`;`))this.p++;else return e}fnat(e){let t=this.p;this.p=e;let n=this.isfunc();return this.p=t,n}isfunc(){if(!(this.isid()&&this.at(`(`,1)))return!1;for(let e=0,t=this.p+1;;t++){let[n,r]=this.t[t];if(n===`NL`||n===`EOF`)return!1;if(n===`op`&&r===`(`&&e++,n===`op`&&r===`)`&&!--e)return this.isop(t+1,`=`)}}stmt(){let n=this.ln(),[i,a]=this.pk();if(i===`kw`){if(a===`pass`)return this.p++,null;if(a===`use`){this.p++;let e=this.ident();if(this.used.has(e))return null;this.used.add(e),Object.hasOwn(this.mods,e)||this.err(`module ${e} is not available here`);let t=new r(this.mods[e],this.mods,this),n=t.program();return t.fnames.forEach(e=>this.fnames.add(e)),t.assigned.forEach(e=>this.assigned.add(e)),n}if(a===`struct`){this.p++;let e=this.ident(),t=[];for(;this.isid();)t.push(this.ident()),this.eat(`,`);return this.structs.set(e,t),null}if(a===`global`){this.p++;do{let e=this.ident();this.fn?.global.add(e)}while(this.eat(`,`));return null}if(a===`while`){this.p++;let e=this.cond();return this.need(`:`),t(`while`,[e,this.suite()],n)}if(a===`if`)return this.p++,this.ifrest(n);if(a===`for`){this.p++;let e=new Map(this.scope),r=this.gens();this.need(`:`);let i=this.suite();return this.scope=e,t(`for`,[r,i],n)}if(a===`return`){if(this.p++,[`NL`,`DEDENT`,`EOF`].includes(this.pk()[0])||this.at(`;`))return t(`return`,[null],n);if(!this.fn)throw new e(n,`return outside a function`);return t(`return`,[this.exprs()],n)}if(a===`break`||a===`continue`)return this.p++,t(a,[],n)}if(this.fn===null&&this.quantlocal===null&&this.isfunc())return this.funcdef();let o=this.exprlist(),[s,c]=this.pk();if(s===`op`&&c===`=`){let e=[o];for(;this.eat(`=`);)e.push(this.exprlist());let r=e.pop(),i=[];for(let a of e.reverse())a=a.map(e=>this.target(e)).map(e=>e.k===`var`&&e.a[0]===`_`?t(`var`,[this.fresh(`_`)],n):e),i.push(t(`set`,[a,a.length>1?r:[this.tup(r,n)]],n)),r.length===1&&a[0].k===`var`&&r[0].k!==`num`&&r[0].k!==`str`&&(r=[a[0]]);return i}if(s===`op`&&c.length>1&&c.at(-1)===`=`&&![`==`,`!=`,`<=`,`>=`,`..=`].includes(c)){this.p++;let e=this.tup(this.exprlist(),n);return o.length!==1&&this.err(`bad target`),t(`aug`,[this.target(o[0]),c.slice(0,-1),e],n)}return t(`expr`,[o],n)}cond(){let e=this.header;this.header=!0;let t=this.expr();return this.header=e,t}ifrest(e){let n=this.cond();this.need(`:`);let r=this.suite(),i=[],a=this.p;if(this.pk()[0]===`NL`&&(this.at(`else`,1)||this.at(`elif`,1))&&this.p++,this.at(`elif`)){let e=this.ln();this.p++,i=[this.ifrest(e)]}else this.eat(`else`)?(this.need(`:`),i=this.suite()):this.p=a;return t(`if`,[n,r,i],e)}exprlist(){let e=[this.expr()];for(;this.eat(`,`);)e.push(this.expr());return e}tup(e,n){return e.length===1?e[0]:t(`tup`,[e],n)}exprs(){let e=this.ln();return this.tup(this.exprlist(),e)}target(e){if(e.k===`tup`)return t(`tup`,[e.a[0].map(e=>this.target(e))],e.ln);if(e.k===`var`){let n=e.a[0];if(this.quantlocal!==null&&!n.includes(`.`)&&!this.quantlocal.has(n)){let r=this.fresh(n);return this.quantlocal.add(n),this.scope.set(n,r),t(`var`,[r],e.ln)}return this.assigned.add(n),e}if(e.k===`idx`||e.k===`fld`)return e;this.err(`bad assignment target`)}funcdef(){let n=this.ln(),r=this.ident(),i=[];for(this.need(`(`);!this.eat(`)`);)i.push(this.ident()),this.eat(`,`);this.need(`=`);let a=[this.scope,this.assigned];this.scope=/* @__PURE__ */ new Map,this.assigned=new Set(i),this.fn={global:/* @__PURE__ */ new Set};let o=this.pk()[0]===`NL`?this.suite():[t(`expr`,[this.exprlist()],n)];if(this.funcs.has(r))throw new e(n,`${r} is defined twice`);return this.funcs.set(r,{name:r,ps:i,body:o,locals:new Set([...this.assigned].filter(e=>!this.fn.global.has(e))),ln:n}),[this.scope,this.assigned]=a,this.fn=null,null}gens(){let e=[],n=!0;for(;;){let r=this.ln();if(this.isid()&&(n||!this.fnames.has(this.pk()[1])||![`id`,`num`,`str`].includes(this.pk(1)[0])||this.at(`in`,1))&&(n||!this.known(this.pk()[1])||this.names_in())){let n=[this.ident()];if(this.at(`,`)&&this.names_in(-1))for(;this.eat(`,`);)n.push(this.ident());if(this.at(`<`)||this.at(`<=`)){let i=this.at(`<=`);this.p++;let a=this.expr(8);e.push(t(`rng`,[this.bind(n[0]),t(`num`,[0]),a,null,i],r))}else if(this.eat(`in`)){let i=this.expr(8);if(this.at(`..`)||this.at(`..=`)){let a=this.at(`..=`);this.p++;let o=this.expr(8),s=null;this.pk()[0]===`id`&&this.pk()[1]===`by`&&(this.p++,s=this.expr(8)),e.push(t(`rng`,[this.bind(n[0]),i,o,s,a],r))}else e.push(t(`each`,[n.map(e=>this.bind(e)),i],r))}else e.push(t(`inf`,[this.bind(n[0])],r))}else e.push(t(`if`,[this.expr()],r));if(n=!1,this.eat(`,`),this.at(`:`)||this.at(`)`)||this.at(`]`)||[`NL`,`EOF`].includes(this.pk()[0])||this.at(`;`))return e}}names_in(e=0){let t=this.p+e,n=this.t;if(n[t]?.[0]!==`id`)return!1;for(;this.isop(t+1,`,`)&&n[t+2]?.[0]===`id`;)t+=2;return n[t+1]?.[0]===`kw`&&n[t+1][1]===`in`&&(t>this.p+e||!this.known(n[t][1]))}known(e){return this.scope.has(e)||this.assigned.has(e)}bind(e){let t=this.fresh(e);return this.scope.set(e,t),t}genstart(){if(!this.isid())return!1;let e=this.pk()[1],t=this.at(`<`,1)||this.at(`<=`,1)||this.at(`in`,1);return t&&this.header&&(this.known(e)||this.gpre.has(e))?!1:t||this.names_in()?!0:!this.fnames.has(e)&&(this.isid(1)||this.at(`:`,1))&&!this.known(e)&&!this.gpre.has(e)&&!i.has(e)}hascolon(e=!1){let t=0,n=0;for(let r=this.p;;r++){let[i,a]=this.t[r];if(i===`EOF`||i===`NL`||e&&i===`op`&&!t&&(a===`;`||a===`=`))return!1;if(i===`op`){if(`([{`.includes(a))t++;else if(`)]}`.includes(a)){if(!t)return!1;t--}else if(a===`?`&&!t)n++;else if(a===`:`&&!t){if(!n)return!0;n--}}}}quant(n){let r=[new Map(this.scope),this.quantlocal];this.quantlocal=/* @__PURE__ */ new Set;let i=this.gens(),a=this.ln(),o;if(this.eat(`:`)){if(this.pk()[0]===`NL`)o=this.suite();else for(o=[];;){let e=this.p,n=[new Map(this.scope),new Set(this.quantlocal)],r=this.stmt();if(r&&!Array.isArray(r)&&r.k===`expr`){this.p=e,[this.scope,this.quantlocal]=n,o.push(t(`expr`,[[this.expr()]],a));break}this.put(o,r),this.need(`;`)}}else n===`count`||n===`any`?o=[t(`expr`,[[t(`num`,[1],a)]],a)]:this.err(`expected ':'`);if([this.scope,this.quantlocal]=r,!o.length||o.at(-1).k!==`expr`)throw new e(a,`this block must end with a value`);return[i,o.length===1&&o[0].a[0].length===1?o[0].a[0][0]:t(`block`,[o.slice(0,-1),this.tup(o.at(-1).a[0],a)],a)]}expr(e=-1){if(e<=-1){++this.level>400&&this.err(`expression nested too deeply`);let e=this.expr(0);if(this.at(`?`)){let n=this.ln();this.p++;let r=this.expr();this.need(`:`),e=t(`cond`,[e,r,this.expr()],n)}return this.level--,e}if(e===h.length)return this.unary();if(!h[e]){if(this.at(`not`)){let n=this.ln();return this.p++,t(`un`,[`not`,this.expr(e)],n)}return this.expr(e+1)}let n=this.expr(e+1),r=(e,n)=>t(`var`,[e],n),i=()=>[`op`,`kw`].includes(this.pk()[0])&&h[e].includes(this.pk()[1]);for(;i()||e===3&&this.at(`not`)&&this.at(`in`,1);){let a=this.ln();if(this.at(`not`)){this.p+=2,n=t(`un`,[`not`,t(`bin`,[`in`,n,this.expr(e+1)],a)],a);continue}let o=this.pk()[1];this.p++;let s=this.expr(e+1),c=n;if(n=t(`bin`,[o,n,s],a),e===3&&this.pk()[0]===`op`&&i()){let i=this.pk()[1];this.p++;let l=this.expr(e+1),u=this.fresh(`c`),d=this.fresh(`c`);n=t(`block`,[[t(`set`,[[r(u,a)],[c]],a),t(`set`,[[r(d,a)],[s]],a)],t(`bin`,[`and`,t(`bin`,[o,r(u,a),r(d,a)],a),t(`bin`,[i,r(d,a),l],a)],a)],a)}}return n}unary(){let e=this.ln();if(this.eat(`-`)){let n=this.unary();return n.k===`num`?t(`num`,[(e=>e instanceof c?new c(-e.v):typeof e==`bigint`?u(-e):e===0?0:-e)(n.a[0])],e):t(`un`,[`-`,n],e)}if(this.eat(`~`))return t(`un`,[`~`,this.unary()],e);if(this.eat(`+`))return this.unary();let n=this.postfix();return this.at(`**`)?(this.p++,t(`bin`,[`**`,n,this.unary()],e)):n}args(e=`)`){let t=[];for(;!this.eat(e);)t.push(this.expr()),this.at(e)||this.need(`,`);return t}postfix(){let e=this.atom();for(;;){let n=this.ln();if(this.at(`[`)){this.p++;let r=()=>{let e=this.at(`]`)?null:this.expr();return this.need(`]`),e};if(this.eat(`:`)){e=t(`slice`,[e,null,r()],n);continue}let i=[this.expr()];if(this.eat(`:`)){e=t(`slice`,[e,i[0],r()],n);continue}for(;this.eat(`,`);)i.push(this.expr());this.need(`]`),e=t(`idx`,[e,i],n)}else if(this.at(`.`)&&[`id`,`kw`].includes(this.pk(1)[0])){let r=this.pk(1)[1];this.p+=2,e=this.eat(`(`)?t(`call`,[r,[e,...this.args()]],n):t(`fld`,[e,r],n)}else return e}}operand(){let[e,t]=this.pk();return e===`num`||e===`str`||e===`id`&&(t!==`by`||this.known(t))||e===`op`&&[`[`,`{`,`-`,`~`].includes(t)||e===`kw`&&(n.has(t)||t===`nil`)}string(n,i){let a=[],o=``,s=0;for(;s<n.length;){let t=n[s];if(t===`\\`)o+=n.slice(s,s+2),s+=2;else if((t===`{`||t===`}`)&&n[s+1]===t)o+=t,s+=2;else if(t===`{`){let t=1,c=s+1;for(;c<n.length&&t;)`([{`.includes(n[c])?t++:`)]}`.includes(n[c])&&t--,c++;if(t)throw new e(i,`unclosed { in string`);let l=n.slice(s+1,c-1),u=``,d=0;t=0;for(let e=0;e<l.length;e++){let n=l[e];if(`([{`.includes(n))t++;else if(`)]}`.includes(n))t--;else if(n===`?`&&!t)d++;else if(n===`:`&&!t){if(d){d--;continue}if(/^(0?\d*(\.\d+)?[xXbde<>]?|[<>^]\d+|q)$/.test(l.slice(e+1))){u=l.slice(e+1),l=l.slice(0,e);break}}}let h=Object.assign(Object.create(r.prototype),this);h.t=m(l).map(([e,t,,n])=>[e,t,i,n]),h.p=0;let g=h.expr();if(h.pk()[0]!==`NL`)throw new e(i,`bad expression in string: ${f(l)}`);o&&=(a.push(p(o)),``),a.push([g,u]),s=c}else o+=t,s++}return o&&a.push(p(o)),a.every(e=>typeof e==`string`)?t(`str`,[a.join(``)],i):t(`fmt`,a,i)}atom(){let[e,r,o]=this.pk();if(e===`num`)return this.p++,t(`num`,[r],o);if(e===`str`)return this.p++,this.string(r,o);if(e===`id`){this.p++;let e=this.known(r),n=this.fnames.has(r);if(r===`sort`&&!e){if(this.genstart()&&this.hascolon(!0))return t(`red`,[`sort`,...this.quant(`sort`)],o);if(this.at(`(`)){if(this.p++,this.genstart()&&this.hascolon()){let e=this.quant(`sort`);return this.need(`)`),t(`red`,[`sort`,...e],o)}this.p--}}if(this.at(`(`)&&!(e&&this.t[this.p][3]))return this.p++,t(`call`,[r,this.args()],o);if((i.has(r)||n||this.structs.has(r))&&!e&&this.operand())return t(`call`,[r,[this.unary()]],o);if(a.has(r)&&this.at(`[`)){this.p++;let e=this.expr();return this.need(`]`),t(`typed`,[r,e],o)}return t(`var`,[this.scope.get(r)??r],o)}if(e===`kw`){if(r===`nil`)return this.p++,t(`nil`,[],o);if(n.has(r)){if(this.p++,this.at(`(`)){if(this.p++,this.genstart()&&this.hascolon()||(r===`count`||r===`any`)&&this.genstart()){let e=this.quant(r);return this.need(`)`),t(`red`,[r,...e],o)}let e=this.args();return e.length>1?t(`nary`,[r,e],o):e.length?t(`redarr`,[r,e[0]],o):this.err(`expected a value`)}return this.genstart()?t(`red`,[r,...this.quant(r)],o):t(`redarr`,[r,this.unary()],o)}if(r===`not`)return this.p++,t(`un`,[`not`,this.unary()],o)}if(e===`op`&&r===`(`){this.p++;let e=this.header;this.header=!1;let t=this.args();return this.header=e,t.length?this.tup(t,o):this.err(`empty parentheses`)}if(e===`op`&&r===`[`){if(this.p++,this.isid()&&this.hascolon()){let e=this.quant(`comp`);return this.need(`]`),t(`comp`,e,o)}return t(`lit`,[this.args(`]`)],o)}if(e===`op`&&r===`{`){this.p++;let e=[];for(;!this.eat(`}`);){let n=this.expr();e.push([n,this.eat(`:`)?this.expr():t(`num`,[1],o)]),this.at(`}`)||this.need(`,`)}return t(`map`,[e],o)}this.err(`unexpected token`)}};function te(e,t={}){let n=new ee(d(e),t),r=n.t;for(let e=0;e<r.length;e++)if(r[e][0]===`id`&&(!e||[`NL`,`INDENT`,`DEDENT`].includes(r[e-1][0])||r[e-1][1]===`;`||r[e-1][1]===`=`)){let t=e;for(;n.isop(t+1,`,`)&&r[t+2]?.[0]===`id`;)t+=2;if(n.isop(t+1,`=`))for(let i=e;i<=t;i++)r[i][0]===`id`&&n.gpre.add(r[i][1])}return{main:n.program(),funcs:n.funcs,structs:n.structs}}var _=class{constructor(e,t=!1){this.a=e,this.mat=t,this.ty=null}},v=class{constructor(e){this.a=e}},y=class{constructor(e,t){this.t=e,this.f=t}},b=class{constructor(){this.m=/* @__PURE__ */ new Map,this.z=void 0}},ne=class extends Error{},re=class extends Error{constructor(e){super(),this.code=e}};const x=Symbol(`zero of a type not seen yet`),S=e=>{throw new ne(e)},C=e=>typeof e==`number`?Number.isInteger(e):typeof e==`bigint`,w=e=>typeof e==`number`||typeof e==`bigint`||e instanceof c,T=e=>typeof e==`number`?e:e instanceof c?e.v:typeof e==`bigint`?Number(e):e===x?0:S(`number expected`),E=e=>typeof e==`number`&&Number.isInteger(e)?e:typeof e==`bigint`?Number(e):e===x?0:S(`an integer is needed here`),D=e=>typeof e==`number`?e!==0:typeof e==`string`?e!==``:e==null||e===x?!1:e instanceof _?e.a.length>0:e instanceof b?e.m.size>0:e instanceof c?e.v!==0:!0,O=e=>typeof e==`number`||typeof e==`bigint`?e:typeof e==`string`?`s`+e:e instanceof v?`t`+e.a.map(e=>{let t=String(O(e));return t.length+`:`+t}).join(``):e instanceof c?`f`+e.v:e===x?0:S(`this cannot be a map key`),k=e=>e===void 0?x:typeof e==`number`||typeof e==`bigint`||e instanceof c?0:typeof e==`string`?``:e instanceof _?new _([]):e instanceof b?new b:e instanceof v?new v(e.a.map(k)):e instanceof y&&e.t.byval?new y(e.t,e.f.map(k)):null;function A(e,t){if(e===x&&(e=typeof t==`string`?``:0),t===x&&(t=typeof e==`string`?``:0),typeof e==`number`&&typeof t==`number`||typeof e==`string`&&typeof t==`string`)return e<t?-1:e>t?1:e===t?0:NaN;if(e instanceof v&&t instanceof v){for(let n=0;n<e.a.length;n++){let r=A(e.a[n],t.a[n]);if(r)return r}return 0}if(typeof e==`bigint`&&typeof t==`bigint`)return e<t?-1:+(e>t);if(w(e)&&w(t)){let n=e instanceof c?e.v:e,r=t instanceof c?t.v:t;return n<r?-1:n>r?1:n==r?0:NaN}S(`these values cannot be compared`)}const ie=(e,t)=>e===t||(e===null||t===null?e===x||t===x:e instanceof y||e instanceof _||e instanceof b?!1:A(e,t)===0),ae=e=>(e=Math.trunc(e),Number.isSafeInteger(e)?e:Number.isFinite(e)?u(BigInt(e)):0),j=(e,t,n)=>{let r=BigInt(t),i=BigInt(n);return u(e===`+`?r+i:e===`-`?r-i:r*i)},oe={"+":`add`,"-":`sub`,"*":`mul`,"//":`div`,"/":`div`,"%":`mod`,"**":`pow`};function se(t,L={}){let r=te(t,L.mods),{funcs:i,structs:a}=r,o=d(L.input??``),s=(L.args??[]).map(e=>d(String(e))),p=``,m=0,h=0,ee=e=>{(p+=e).length>65536&&se()},se=()=>{if(p){let e=p;p=``,L.print(f(e))}},M=e=>{if(!Number.isFinite(e))return e>0?`inf`:e<0?`-inf`:`nan`;let t=String(Math.abs(e)),n=/^(\d)(?:\.(\d+))?e([+-]\d+)$/.exec(t),r=e<0?`-`:``;if(!n)return r+t;let i=n[1]+(n[2]??``),a=+n[3];return r+(a<0?`0.`+`0`.repeat(-a-1)+i:i.padEnd(a+1,`0`))},ce=(e,t)=>{if(!Number.isFinite(e))return M(e);let n=/* @__PURE__ */ new DataView(/* @__PURE__ */ new ArrayBuffer(8));n.setFloat64(0,Math.abs(e));let r=n.getBigUint64(0),i=Number(r>>52n)||1,a=r&4503599627370495n|(r>>52n?1n<<52n:0n),o=1075-i,s=a*10n**BigInt(t);if(o>0){let e=BigInt(o),t=s>>e,n=s-(t<<e),r=1n<<e-1n;s=t+(n>r||n===r&&t&1n?1n:0n)}else s<<=BigInt(-o);let c=s.toString().padStart(t+1,`0`);return(e<0||Object.is(e,-0)?`-`:``)+(t?c.slice(0,-t)+`.`+c.slice(-t):c)},le=e=>!(e===null||e instanceof _||e instanceof b||e instanceof y),N=e=>e instanceof y&&i.has(e.t.name+`_str`)?er(i.get(e.t.name+`_str`),[e]):P(e);function P(e){return typeof e==`string`?e:typeof e==`number`?Number.isInteger(e)&&Math.abs(e)<1e21?String(e):M(e):e instanceof c?M(e.v):typeof e==`bigint`?String(e):e===x?`0`:e===null?`nil`:e instanceof v||e instanceof y?(e.a??e.f).filter(le).map(P).join(` `):e instanceof _?e.a.map(P).join(e.a[0]instanceof _||e.a[0]instanceof v?`
`:` `):e instanceof b?[...e.m.values()].map(([e,t])=>P(e)+` `+P(t)).join(`
`):``}function ue(e,t){if(!t)return N(e);if(t===`q`)return typeof e==`string`?(e=>`"`+e.replace(/["\\\x00-\x1f]/g,e=>e===`"`?`\\"`:e===`\\`?`\\\\`:e===`
`?`\\n`:e===`	`?`\\t`:e===`\r`?`\\r`:`\\u`+e.charCodeAt(0).toString(16).padStart(4,`0`))+`"`)(e):N(e);e===x&&(e=0);let n=t[0]===`<`,r=t[0]===`>`,i=t.replace(/^[<>^]/,``),a=10,o=` `,s=i.at(-1);`xXbde`.includes(s)&&(a=s===`x`||s===`X`?16:s===`b`?2:10,i=i.slice(0,-1));let[c,l]=i.split(`.`),u=+c||0;if(c.length>1&&c[0]===`0`&&(o=`0`),(u>1e6||+l>1e3)&&S(`format is too wide`),typeof e==`string`)return r?e.padStart(u):e.padEnd(u);if(w(e)||S(`format specification needs a number or string`),l)return ce(T(e),+l).padStart(u);if(!C(e))return n?M(T(e)).padEnd(u):M(T(e)).padStart(u);if(n)return String(e).padEnd(u);let d=a===10?String(e):(typeof e==`number`&&e>=0?e:BigInt.asUintN(64,BigInt(e))).toString(a);return s===`X`&&(d=d.toUpperCase()),o===`0`&&d[0]===`-`?`-`+d.slice(1).padStart(u-1,`0`):d.padStart(u,o)}let de=(e,t)=>{if(e=e.trim(),!/^[+-]?\d{1,400}$/.test(e))return t??S(`not a number`);let n=BigInt(e.replace(/^[+-]/,``));return u(e[0]===`-`?-n:n)};function F(e,t,n){let r=(t instanceof y?t:n).t.name,a=`${r}_${oe[e]??`cmp`}`,o=i.get(a);if(!o)return;let s=t=>t instanceof y||e===`**`?t:er(i.get(r+`_int`)??S(`${r}_int is missing`),[t]);return er(o,[s(t),s(n)])}function et(e,t){if(typeof e==`number`&&typeof t==`number`){let n=e+t;return Number.isInteger(n)?Number.isInteger(e)&&Number.isInteger(t)?Number.isSafeInteger(n)?n:j(`+`,e,t):new c(n):n}return typeof e==`string`&&typeof t==`string`?(e.length+t.length>1<<28&&S(`text is too long`),e+t):e===x?t===x?0:t:t===x?e:e instanceof _&&t instanceof _?new _(e.a.concat(t.a)):e instanceof y||t instanceof y?F(`+`,e,t)??S(`operator + does not work here`):((typeof e==`string`||typeof t==`string`)&&S(`operator + does not work on a string and another type; use "{x}" or str`),C(e)&&C(t)?j(`+`,e,t):l(T(e)+T(t)))}function tt(e,t){if(typeof e==`number`&&typeof t==`number`){let n=e*t;return Number.isInteger(n)?Number.isInteger(e)&&Number.isInteger(t)?Number.isSafeInteger(n)?n+0:j(`*`,e,t):new c(n):n}if(e instanceof y||t instanceof y)return F(`*`,e,t)??S(`operator * does not work here`);if(typeof e==`string`){let n=Math.max(0,E(t));return e.length*n>1<<28&&S(`text is too long`),e.repeat(n)}if(e instanceof _){let n=Math.max(0,E(t)),r=e.a.length;n*r>2e7&&S(`list is too long for the browser edition`);let i=Array(n*r);for(let t=0;t<i.length;t++)i[t]=e.a[t%r];let a=new _(i);return a.ty=e.ty,a}return C(e)&&C(t)?j(`*`,e,t):l(T(e)*T(t))}function I(e,t){if(typeof e==`number`&&typeof t==`number`){let n=e-t;return Number.isInteger(n)?Number.isInteger(e)&&Number.isInteger(t)?Number.isSafeInteger(n)?n:j(`-`,e,t):new c(n):n}return e instanceof y||t instanceof y?F(`-`,e,t)??S(`operator - does not work here`):(e===x&&(e=0),t===x&&(t=0),C(e)&&C(t)?j(`-`,e,t):l(T(e)-T(t)))}let nt=e=>typeof e==`number`&&(e|0)===e;function rt(e,t,n){if(t===x&&(t=0),n===x&&(n=0),C(t)&&C(n)||S(`operator ${e} needs integers`),nt(t)&&nt(n)){if(e===`&`)return t&n;if(e===`|`)return t|n;if(e===`^`)return t^n;if(e===`>>`&&n>=0)return t>>Math.min(n,31)}if(typeof t==`number`&&typeof n==`number`&&t>=0&&n>=0&&n<64){if(e===`>>`||e===`>>>`)return Math.floor(t/2**n);if(e===`<<`&&t*2**n<=2**53-1)return t*2**n}let r=BigInt(t),i=BigInt(n),a=i&63n;return u(e===`&`?r&i:e===`|`?r|i:e===`^`?r^i:e===`<<`?r<<a:e===`>>`?r>>a:BigInt.asUintN(64,r)>>a)}let it={"+":et,"-":I,"*":tt,"%":function(e,t){if(e instanceof y||t instanceof y)return F(`%`,e,t)??S(`operator % does not work here`);if(e===x&&(e=0),typeof e==`number`&&typeof t==`number`&&Number.isInteger(e)&&Number.isInteger(t)){t||S(`division by zero`);let n=e%t;return(n&&n<0!=t<0?n+t:n)+0}if(C(e)&&C(t)){let n=BigInt(e),r=BigInt(t);r||S(`division by zero`);let i=n%r;return u(i&&i<0n!=r<0n?i+r:i)}let n=T(e),r=T(t),i=n%r;return l(i&&i<0!=r<0?i+r:i)},"**":function(e,t){if(e instanceof y||t instanceof y)return F(`**`,e,t)??S(`operator ** does not work here`);if(C(e)&&C(t)&&t>=0){let n=T(e)**T(t);if(Number.isSafeInteger(n))return n;let r=BigInt(e),i=BigInt(t),a=1n;for(;i;)i&1n&&(a=BigInt.asIntN(64,a*r)),r=BigInt.asIntN(64,r*r),i>>=1n;return u(a)}return l(T(e)**T(t))},"//":function(e,t){if(e instanceof y||t instanceof y)return F(`//`,e,t)??S(`operator // does not work here`);if(e===x&&(e=0),typeof e==`number`&&typeof t==`number`&&Number.isInteger(e)&&Number.isInteger(t)){t||S(`division by zero`);let n=e%t,r=(e-n)/t;return(n&&n<0!=t<0?r-1:r)+0}if(C(e)&&C(t)){let n=BigInt(e),r=BigInt(t);r||S(`division by zero`);let i=n/r;return u(n%r&&n<0n!=r<0n?i-1n:i)}return l(Math.floor(T(e)/T(t)))},in:(e,t)=>+((e,t)=>t instanceof b?t.m.has(O(e)):t instanceof _?t.a.some(t=>ie(t,e)):typeof t==`string`?typeof e==`string`?t.includes(e):C(e)&&e>=0&&e<256&&t.includes(String.fromCharCode(T(e))):t!==x&&S(`in needs a map, list or string`))(e,t),"/":(e,t)=>e instanceof y||t instanceof y?F(`/`,e,t):l(T(e)/T(t)),...Object.fromEntries([`&`,`|`,`^`,`<<`,`>>`,`>>>`].map(e=>[e,(t,n)=>rt(e,t,n)]))},n=e=>(t,n)=>{if((t instanceof y||n instanceof y)&&t!==null&&n!==null){let r=F(`cmp`,t,n);if(r!==void 0)return+e(T(r))}return+e(A(t,n))},at=(e,t)=>(e instanceof y||t instanceof y)&&e!==null&&t!==null?(n=>n===void 0?e===t:T(n)===0)(F(`cmp`,e,t)):ie(e,t);Object.assign(it,{"==":(e,t)=>+at(e,t),"!=":(e,t)=>+!at(e,t),"<":n(e=>e<0),"<=":n(e=>e<=0),">":n(e=>e>0),">=":n(e=>e>=0)});let R=(e,t,n)=>(n&&(t+=e.length),t>=0&&t<e.length?t:S(`index out of range`)),ot={u8:e=>T(rt(`&`,e,255)),u16:e=>T(rt(`&`,e,65535)),u32:e=>T(rt(`&`,e,0xffffffff)),i32:e=>nt(e)?e:Number(BigInt.asIntN(32,BigInt(e))),i64:e=>e,f32:e=>l(Math.fround(T(e))),f64:e=>l(T(e))};function z(e,t,n){if(e instanceof b){let n=e.m.get(O(t.length===1?t[0]:new v(t)));return n?n[1]:k(e.z)}if(e===null&&S(`nil has no elements`),e===x)return x;for(let r=0;r<t.length;r++)e instanceof _?e=e.a[R(e.a,E(t[r]),n[r])]:typeof e==`string`?e=e.charCodeAt(R(e,E(t[r]),n[r])):e instanceof v?e=e.a[R(e.a,E(t[r]),n[r])]:S(`this value cannot be indexed`);return e}function st(e,t,n,r){if(r===void 0&&S(`this function returns nothing`),e instanceof b){let n=t.length===1?t[0]:new v(t),i=O(n),a=e.m.get(i);r!==x&&r!==null?e.z=r:r===null&&e.z===void 0&&(e.z=null),a?a[1]=r:(e.m.size>4e6&&S(`map is too large for the browser edition`),e.m.set(i,[n,r]))}else{for(let r=0;r<t.length-1;r++)e=z(e,[t[r]],[n[r]]);typeof e==`string`&&S(`strings cannot be modified`),e instanceof _||S(`this value cannot be changed by index`),e.a[R(e.a,E(t.at(-1)),n.at(-1))]=e.ty?ot[e.ty](r):r}}let B=(e,t)=>{e instanceof y||S(e===null||e===x?`nil has no field ${t} (a real program would crash here)`:`no field ${t}`);let n=e.t.ix.get(t);return n===void 0?S(`${e.t.name} has no field ${t}`):n};function ct(e,t,n){if(e instanceof _){let r=e.a,i=r.length,a=t>1&&r[0]instanceof v&&r[0].a.length===t;for(let e=0;e<i&&e<r.length;e++)if(n(t===1?[r[e]]:a?r[e].a:[e,r[e]]))return!0}else if(e instanceof b){for(let[r,i]of[...e.m])if(e.m.get(r)===i&&n(t===1?[i[0]]:i))return!0}else if(typeof e==`string`){for(let r=0;r<e.length;r++)if(n(t===1?[e.charCodeAt(r)]:[r,e.charCodeAt(r)]))return!0}else e!==x&&e!==null&&S(`cannot iterate over this value`);return!1}let lt=e=>{if(e instanceof _)return e.mat?e.a.flatMap(e=>e.a):e.a;let t=[];return ct(e,1,e=>{t.push(e[0])}),t},ut=(e,t)=>{t.length||S(`empty list`);let n=t[0],r=e===`max`?1:-1;for(let e of t)A(e,n)*r>0&&(n=e);return t.some(e=>e instanceof c||typeof e==`number`&&!Number.isInteger(e))&&C(n)?l(T(n)):n},V=e=>e===x?0:e,H=(e,t)=>typeof e==`string`?e:e===x?``:S(`${t} needs a string`),U=(e,t)=>e instanceof _?e:e===x?new _([]):S(`${t} needs a list`),W={len:e=>e instanceof _?e.a.length:typeof e==`string`?e.length:e instanceof b?e.m.size:e===x||e===null?0:S(`len needs a list, map or string`),int:(e,t)=>typeof e==`string`?de(e,t):C(e)?e:ae(T(e)),float:e=>typeof e==`string`?(e=>(e=e.trim(),/^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/i.test(e)||S(`not a number`),l(+e)))(e):l(T(e)),str:N,chr:e=>String.fromCharCode(E(e)&255),floor:e=>C(e)?e:ae(Math.floor(T(e))),ceil:e=>C(e)?e:ae(Math.ceil(T(e))),abs:e=>e===x?0:C(e)?e<0?I(0,e):e:l(Math.abs(T(e))),ones:e=>{let t=BigInt.asUintN(64,BigInt(V(e))),n=0;for(;t;t&=t-1n)n++;return n},...Object.fromEntries([`sqrt`,`exp`,`log`,`sin`,`cos`,`tan`,`atan`].map(e=>[e,(e=>t=>w(t)||t===x?l(e(T(t))):S(`number expected`))(Math[e])])),atan2:(e,t)=>l(Math.atan2(T(e),T(t))),pow:(e,t)=>l(T(e)**T(t)),push:(e,t)=>{(e=U(e,`push`)).a.length>=2e7&&S(`list is too long for the browser edition`),e.a.push(e.ty?ot[e.ty](t):t)},pop:(e,t)=>(e=U(e,`pop`).a,t===void 0?e.length?e.pop():S(`index out of range`):e.splice(R(e,E(t)),1)[0]),insert:(e,t,n)=>{e=U(e,`insert`).a,((t=E(t))<0||t>e.length)&&S(`index out of range`),e.splice(t,0,n)},del:(e,t)=>{e instanceof b?e.m.delete(O(t)):e!==x&&S(`del needs a map`)},clear:e=>{e instanceof _?e.a.length=0:e instanceof b&&e.m.clear()},resize:(e,t)=>{((t=E(t))<0||t>2e7)&&S(`value out of range`),e=U(e,`resize`);let n=k(e.a[0]);for(;e.a.length<t;)e.a.push(V(n));e.a.length=t},split:(e,t)=>new _(t===void 0?H(e,`split`).split(/[ \t\r\n\v\f]+/).filter(e=>e):t===``?S(`empty separator`):H(e,`split`).split(t)),join:(e,t)=>U(e,`join`).a.map(e=>H(e,`join`)).join(H(t,`join`)),find:(e,t,n)=>H(e,`find`).indexOf(t,n===void 0?0:E(n)),replace:(e,t,n)=>H(e,`replace`).split(t).join(n),upper:e=>H(e,`upper`).replace(/[a-z]+/g,e=>e.toUpperCase()),lower:e=>H(e,`lower`).replace(/[A-Z]+/g,e=>e.toLowerCase()),trim:e=>H(e,`trim`).replace(/^[ \t\r\n\v\f]+|[ \t\r\n\v\f]+$/g,``),starts:(e,t)=>+H(e,`starts`).startsWith(t),ends:(e,t)=>+H(e,`ends`).endsWith(t),sort:e=>new _(U(e,`sort`).a.map((e,t)=>[e,t]).sort((e,t)=>A(e[0],t[0])||e[1]-t[1]).map(e=>e[0])),rev:e=>typeof e==`string`?[...e].reverse().join(``):new _([...U(e,`rev`).a].reverse()),copy:e=>{if(e instanceof b){let t=new b;t.z=e.z;for(let[n,r]of e.m)t.m.set(n,[...r]);return t}let t=new _([...U(e,`copy`).a],e.mat);return t.ty=e.ty,e.mat&&(t.a=t.a.map(e=>new _([...e.a]))),t},keys:e=>new _(e instanceof b?[...e.m.values()].map(e=>e[0]):[]),vals:e=>new _(e instanceof b?[...e.m.values()].map(e=>e[1]):[]),swap:(e,t,n)=>{e=U(e,`swap`).a,t=R(e,E(t)),n=R(e,E(n)),[e[t],e[n]]=[e[n],e[t]]},get:(e,t,n)=>{let r=e instanceof b?e.m.get(O(t)):null;return r?r[1]:n},put:(...e)=>{ee(e.map(N).join(` `))},exit:e=>{throw new re(E(e))},flush:()=>{},bytes:e=>U(e,`bytes`).a.map(e=>String.fromCharCode(E(e)&255)).join(``),bits:e=>{let t=/* @__PURE__ */ new DataView(/* @__PURE__ */ new ArrayBuffer(8));return t.setFloat64(0,T(e)),u(t.getBigInt64(0))},mulhi:(e,t)=>u(BigInt(e)*BigInt(t)>>64n),read:()=>S(`files are not available in the browser`),write:()=>S(`files are not available in the browser`)},dt={arg:()=>s.length?de(s[0]):S(`index out of range`),args:()=>new _([...s]),input:()=>{let e=o.slice(h);return h=o.length,e},lines:()=>{let e=o.slice(h);h=o.length;let t=e.split(`
`);return t.at(-1)===``&&t.pop(),new _(t)},line:()=>{h>=o.length&&S(`end of input`);let e=o.indexOf(`
`,h);e<0&&(e=o.length);let t=o.slice(h,e);return h=e+1,t},words:()=>new _(o.slice(h).split(/[ \t\r\n]+/).filter(e=>e)),ints:()=>new _(o.split(/[ \t\r\n,]+/).filter(e=>e).map(e=>de(e))),time:()=>l(performance.now()/1e3),inf:()=>1/0,pi:()=>Math.PI},G=[],en=/* @__PURE__ */ new Map,tn=/* @__PURE__ */ new Map;for(let[e,t]of a)tn.set(e,{name:e,n:t?.length??0,ix:new Map((t??[]).map((e,t)=>[e,t])),z:[],byval:!0});let K=null,nn=[r.main,...[...i.values()].map(e=>e.body)],rn=/* @__PURE__ */ new Set;for(let e of g(nn))if(e.k===`set`)for(let t of e.a[0])t.k===`fld`&&rn.add(t.a[1]);else e.k===`aug`&&e.a[0].k===`fld`&&rn.add(e.a[0].a[1]);for(let e of tn.values())for(let t of e.ix.keys())rn.has(t)&&(e.byval=!1);let an=/* @__PURE__ */ new Set;for(let e of g(r.main))e.k===`var`&&an.add(e.a[0]);for(let e of i.values())for(let t of g(e.body))(t.k===`set`?t.a[0]:t.k===`aug`?[t.a[0]]:[]).some(t=>t.k===`var`&&!e.locals.has(t.a[0])&&!t.a[0].includes(`.`)&&an.add(t.a[0]));let on=e=>{if(K&&(K.locals.has(e)||e.includes(`.`))){let t=K.slots.get(e);return t===void 0&&K.slots.set(e,t=K.slots.size),[t,!0]}let t=en.get(e);return t===void 0&&en.set(e,t=en.size),[t,!1]},q=/* @__PURE__ */ new Set;function J(e){q.add(e);let[t,n]=on(e);return n?(e,n)=>{e[t]=n}:(e,n)=>{G[t]=n}}let Y=e=>e.k===`num`&&w(e.a[0])&&T(e.a[0])<0,X=e=>{let t=e.map(Z);return e=>{let n=Array(t.length);for(let r=0;r<n.length;r++)n[r]=t[r](e);return n}};function Z(t){let{k:n,a:r,ln:a}=t;switch(n){case`num`:case`str`:{let e=r[0];return()=>e}case`nil`:return()=>null;case`var`:{let t=r[0];if(K?K.locals.has(t)||t.includes(`.`)||an.has(t)&&$.has(t):t.includes(`.`)||$.has(t)){let[e,n]=on(t);return n?t=>t[e]===void 0?x:t[e]:()=>G[e]===void 0?x:G[e]}if(Object.hasOwn(dt,t)){let e=dt[t];return()=>(m=a,e())}throw new e(a,i.has(t)||tn.has(t)||Object.hasOwn(W,t)?`${t} needs arguments`:`unknown name ${t}`)}case`bin`:{let[e]=r,t=Z(r[1]),n=Z(r[2]);if(e===`and`)return e=>+(D(t(e))&&D(n(e)));if(e===`or`)return e=>+(D(t(e))||D(n(e)));let i=it[e];return e===`**`&&Y(r[2])?e=>(m=a,l(T(t(e))**T(n(e)))):e=>{let r=t(e),o=n(e);return m=a,i(r,o)}}case`un`:{let e=Z(r[1]);return r[0]===`not`?t=>+!D(e(t)):r[0]===`~`?t=>{let n=e(t);return m=a,I(I(0,n),1)}:t=>{let n=e(t);return m=a,n instanceof c?new c(-n.v):typeof n==`number`&&!Number.isInteger(n)?-n:I(0,n)}}case`cond`:{let[e,t,n]=r.map(Z);return r=>D(e(r))?t(r):n(r)}case`tup`:{let e=X(r[0]);return t=>new v(e(t))}case`lit`:{let e=X(r[0]);return t=>new _(e(t))}case`map`:{let e=X(r[0].map(e=>e[0])),t=X(r[0].map(e=>e[1]));return n=>{let r=new b,i=e(n),a=t(n);return i.forEach((e,t)=>st(r,[e],[],a[t])),r}}case`typed`:{let e=Z(r[1]),t=r[0];return n=>{let r=E(e(n));m=a,(r<0||r>2e7)&&S(`value out of range`);let i=new _(Array(r).fill(t[0]===`f`?new c(0):0));return i.ty=t,i}}case`fmt`:{let e=r.map(e=>typeof e==`string`?e:[Z(e[0]),e[1]]);return t=>{let n=``;for(let r of e)if(typeof r==`string`)n+=r;else{let e=r[0](t);m=a,n+=ue(e,r[1])}return n}}case`idx`:{let e=Z(r[0]),t=X(r[1]),n=r[1].map(Y);return r=>{let i=e(r),o=t(r);return m=a,z(i,o,n)}}case`slice`:{let e=Z(r[0]),t=r[1]&&Z(r[1]),n=r[2]&&Z(r[2]);return r=>{let i=e(r),o=t?E(t(r)):0,s=n?E(n(r)):1/0;m=a;let c=typeof i==`string`?i:U(i,`a slice`).a,l=c.length,u=e=>Math.min(l,Math.max(0,e<0?e+l:e)),d=c.slice(u(o),Math.max(u(o),u(s)));if(typeof d==`string`)return d;let f=new _(d,i.mat);return f.ty=i.ty,f}}case`fld`:{let e=Z(r[0]),t=r[1];return n=>{let r=e(n);m=a;let i=r===null||r===x?B(r,t):r.f[B(r,t)];return i===void 0?x:i}}case`block`:{let e=Q(r[0]),t=Z(r[1]);return n=>(e(n),t(n))}case`nary`:{let e=X(r[1]),t=r[0];return n=>{let r=e(n).map(V);if(m=a,t===`min`||t===`max`)return ut(t,r);S(`${t} takes one list`)}}case`redarr`:{let e=Z(r[1]),t=r[0];return n=>{let r=e(n),i=lt(r);if(m=a,t===`sum`||t===`prod`){let e=t===`sum`?0:1;for(let n of i)e=t===`sum`?et(e,n):tt(e,n);return e}return t===`max`||t===`min`?ut(t,i):t===`any`?+i.some(D):t===`all`?+i.every(D):t===`count`?i.filter(D).length:i.indexOf(ut(t.slice(3),i))}}case`red`:return cn(t);case`comp`:return ln(t);case`call`:return un(t)}throw new e(a,`unexpected ${n}`)}function sn(t,n){let r=t.map((r,i)=>{if(r.k===`inf`){let a=r.a[0],o=new Set(t.slice(i+1).flatMap(e=>e.k===`rng`||e.k===`inf`?[e.a[0]]:e.k===`each`?e.a[0]:[]));for(let e of g([n,t.slice(i+1)]))if(e.k===`idx`){let t=e.a[1].findIndex(e=>e.k===`var`&&e.a[0]===a);if(t<0||[...g(e.a[0])].some(e=>e.k===`var`&&e.a[0]===a))continue;let n=t&&![...g(e.a[1].slice(0,t))].some(e=>e.k===`var`&&o.has(e.a[0]))?e.a[1].slice(0,t):t?e.a[1].slice(0,t).map(()=>({k:`num`,a:[0],ln:r.ln})):null;return{k:`rng`,a:[a,{k:`num`,a:[0],ln:r.ln},{k:`dim`,a:[e.a[0],n],ln:r.ln},null,!1],ln:r.ln}}throw new e(r.ln,`cannot infer the range of ${a.split(`.`)[0]}; write ${a.split(`.`)[0]}<n`)}return r}).map(e=>{if(e.k===`if`){let t=Z(e.a[0]);return e=>n=>D(t(n))?e(n):!1}if(e.k===`each`){let t=Z(e.a[1]),n=e.a[0].map(J),r=n.length;return i=>a=>{let o=t(a);return m=e.ln,ct(o,r,e=>{for(let t=0;t<r;t++)n[t](a,e[t]);return i(a)})}}let[t,n,r,i,a]=e.a,o=Z(n),s=J(t),c=i?Z(i):()=>1,l;if(r.k===`dim`){let e=Z(r.a[0]),t=r.a[1]&&X(r.a[1]);l=n=>{let r=e(n);return t&&(r=z(r,t(n),t(n).map(()=>!1))),W.len(r)}}else l=Z(r);return t=>n=>{let r=E(o(n)),i=T(l(n)),u=E(c(n));if(m=e.ln,u||S(`step is zero`),u>0){for(let e=r;a?e<=i:e<i;e+=u)if(s(n,e),t(n))return!0}else for(let e=r;a?e>=i:e>i;e+=u)if(s(n,e),t(n))return!0;return!1}});return e=>r.reduceRight((e,t)=>t(e),e)}function cn({a:[e,t,n],ln:r}){let i=sn(t,n),a=Z(n),o=t.find(e=>e.k!==`if`),s=o&&Z({k:`var`,a:[o.k===`each`?o.a[0][0]:o.a[0]],ln:r}),c=[],l=i(e=>u(e,c.at(-1))),u=e===`any`?(e,t)=>D(a(e))&&(t.v=1,!0):e===`all`?(e,t)=>!D(a(e))&&(t.v=0,!0):e===`count`?(e,t)=>{D(a(e))&&t.v++}:e===`sum`?(e,t)=>{let n=a(e);m=r,t.v=et(t.v,n)}:e===`prod`?(e,t)=>{let n=a(e);m=r,t.v=tt(t.v,n)}:e===`sort`?(e,t)=>{let n=a(e);t.l.push([n,s(e)])}:(t,n)=>{let i=V(a(t));m=r,(n.v===void 0||(/max/.test(e)?A(i,n.v)>0:A(i,n.v)<0))&&(n.v=i,s&&(n.at=s(t)))};return t=>{let n={v:e===`all`||e===`prod`?1:[`any`,`count`,`sum`].includes(e)?0:void 0,l:[],at:0};c.push(n);try{l(t)}finally{c.pop()}if(e===`sort`){let e=n.l.map((e,t)=>[e[0],t,e[1]]);return m=r,new _(e.sort((e,t)=>A(e[0],t[0])||e[1]-t[1]).map(e=>e[2]))}return n.v===void 0&&(m=r,S(`empty list`)),e.startsWith(`arg`)?n.at:n.v}}function ln(e){let[t,n]=e.a,r=e.rec,i=t.length===2&&t.every(e=>e.k===`rng`||e.k===`inf`),a=r&&J(r),o=[],s=e=>{e.length>=2e7&&S(`list is too long for the browser edition`)},c=sn(t,n),l=Z(n),u=i&&Z({k:`var`,a:[t[0].a[0]],ln:e.ln}),d=c(t=>{let n=o.at(-1),r=n.l;if(i){let e=u(t);e!==n.i&&(n.i=e,r.a.push(new _([]))),r=r.a.at(-1)}let a=l(t);m=e.ln,a===void 0&&S(`this function returns nothing`),s(r.a),r.a.push(a===x?0:a)});return e=>{let t={l:new _([],i),i:void 0};o.push(t),a&&a(e,t.l);try{d(e)}finally{o.pop()}return t.l}}function un({a:[t,n],ln:r}){let a=i.get(t),o=tn.get(t);if(a){if(n.length!==a.ps.length)throw new e(r,`${t} takes ${a.ps.length} arguments`);let i=X(n);return e=>{let t=i(e);return m=r,er(a,t)}}if(o){if(n.length>o.n)throw new e(r,`${t} has ${o.n} fields`);let i=X(n);return e=>{let t=i(e);for(t.forEach((e,t)=>{e!==null&&e!==x&&(o.z[t]=e)});t.length<o.n;){let e=k(o.z[t.length]);t.push(e)}return new y(o,t)}}if(t===`tally`&&n.length===1){let e=Z(n[0]);return t=>{let n=new b,i=e(t);m=r,n.z=0;for(let e of lt(i)){let t=O(e),r=n.m.get(t);r?r[1]++:n.m.set(t,[e,1])}return n}}if(!Object.hasOwn(W,t))throw new e(r,`unknown function ${t}`);let s=W[t],c=t===`push`||t===`insert`,l=X(n.slice(1)),u=n.length?c?tr(n[0],()=>new _([])):Z(n[0]):null;if(n.length<s.length&&![`int`,`pop`,`split`,`find`].includes(t)||!n.length&&![`put`,`flush`].includes(t))throw new e(r,`${t} needs ${Math.max(1,s.length)} argument${s.length>1?`s`:``}`);return u?e=>{let t=u(e),n=l(e);return m=r,s(t,...n)}:()=>(m=r,s())}let dn=0;function er(e,t){++dn>6e3&&S(`recursion is too deep for the browser edition`);let n=Array(e.slots.size);for(let e=0;e<t.length;e++)n[e]=t[e];try{return e.code(n)===rr?n.ret:void 0}finally{dn--}}function tr(e,t){if(e.k!==`idx`&&e.k!==`fld`&&e.k!==`var`)return Z(e);if(e.k===`idx`){let n=tr(e.a[0],()=>new b),r=X(e.a[1]),i=e.a[1].map(Y);return a=>{let o=n(a),s=r(a);m=e.ln;let c=z(o,s,i);return o instanceof b&&!o.m.has(O(s.length===1?s[0]:new v(s)))&&(c===x||typeof c==`object`&&c)&&(c===x&&(c=t()),st(o,s,i,c)),c}}let n=Z(e);if(e.k===`fld`||!($.has(e.a[0])||K?.locals.has(e.a[0])||e.a[0].includes(`.`)))return n;let r=(([e,t])=>t?(t,n)=>{t[e]=n}:(t,n)=>{G[e]=n})(on(e.a[0]));return e=>{let i=n(e);return i===x&&(i=t(),r(e,i)),i}}function nr(e){if(e.k===`var`)return J(e.a[0]);if(e.k===`tup`){let t=e.a[0].map(nr);return(e,n)=>{let r=n instanceof v||n instanceof _?n.a:S(`cannot unpack this value`);(r.length<t.length||n instanceof v&&r.length!==t.length)&&S(`${t.length} names for ${r.length} values`),t.forEach((t,n)=>t(e,r[n]))}}if(e.k===`idx`){let t=tr(e.a[0],()=>new b),n=X(e.a[1]),r=e.a[1].map(Y);return(i,a)=>{let o=t(i),s=n(i);m=e.ln,st(o,s,r,a)}}let t=Z(e.a[0]),n=e.a[1];return(r,i)=>{let a=t(r);m=e.ln,a.f?.length?a.f[B(a,n)]=i:B(a,n)}}let rr=3;function Q(e){let t=e.map(ir);return t.length===1?t[0]:e=>{for(let n=0;n<t.length;n++){let r=t[n](e);if(r)return r}}}function ir(t){let{k:n,a:r,ln:a}=t;if(n===`expr`){let e=r[0].map(Z),t=r[0].length===1&&r[0][0].k===`call`&&r[0][0].a[0]===`pop`&&!i.has(`pop`);return n=>{if(e.length===1){let r=e[0](n);r!==void 0&&!t&&(m=a,ee(N(r)+`
`))}else{let t=e.map(e=>e(n));m=a,ee(t.map(N).join(` `)+`
`)}}}if(n===`set`){let[t,n]=r;if(t.length===1&&n.length===1){let e=t[0],r=n[0];e.k===`var`&&r.k===`comp`&&!q.has(e.a[0])&&[...g(r.a[1])].some(t=>t.k===`var`&&t.a[0]===e.a[0])&&(r.rec=e.a[0]);let i=Z(r),o=nr(e);return e=>{let t=i(e);m=a,t===void 0&&S(`this function returns nothing`),o(e,t)}}if(n.length===1){let e=Z(n[0]),r=nr({k:`tup`,a:[t],ln:a});return t=>{let n=e(t);m=a,r(t,n)}}if(t.length!==n.length)throw new e(a,`${t.length} names for ${n.length} values`);let i=X(n),o=t.map(nr);return e=>{let t=i(e);m=a,o.forEach((n,r)=>n(e,t[r]))}}if(n===`aug`){let[e,t,n]=r,o=Z(n),s=it[t],c=(e,n)=>{if(t===`+`){if(e instanceof _){if(n instanceof _&&!(e.a[0]instanceof _&&!(n.a[0]instanceof _)&&n.a.length)){e.a.length+n.a.length>2e7&&S(`list is too long for the browser edition`);for(let t of[...n.a])e.a.push(e.ty?ot[e.ty](t):t)}else W.push(e,V(n));return e}if(e===x)return n instanceof _?new _([...n.a]):n instanceof v||n instanceof b||n instanceof y&&!i.has(n.t.name+`_add`)?new _([n]):n}return s(V(e),n)};if(e.k===`var`){let t=Z(e),n=J(e.a[0]);return e=>{let r=o(e),i=t(e);m=a;let s=c(i,r);s!==i&&n(e,s)}}if(e.k===`idx`){let t=tr(e.a[0],()=>new b),n=X(e.a[1]),r=e.a[1].map(Y);return e=>{let i=t(e),s=n(e),l=o(e);m=a,st(i,s,r,c(z(i,s,r),l))}}let l=Z(e.a[0]),u=e.a[1];return e=>{let t=l(e),n=o(e);m=a;let r=B(t,u);t.f[r]=c(t.f[r],n)}}if(n===`if`){let e=Z(r[0]),t=Q(r[1]),n=Q(r[2]);return r=>D(e(r))?t(r):n(r)}if(n===`while`){let e=Z(r[0]),t=Q(r[1]);return n=>{for(;D(e(n));){let e=t(n);if(e===1)break;if(e===3)return e}}}if(n===`for`){let e=sn(r[0],r[1]),t=Q(r[1]),n=[],i=e(e=>{let r=t(e);return r&&r!==2?(n[n.length-1]=r,!0):!1});return e=>{n.push(0);let t;try{i(e)}finally{t=n.pop()}if(t===3)return t}}if(n===`return`){let e=r[0]&&Z(r[0]);return t=>(t.ret=e?e(t):void 0,3)}if(n===`break`)return()=>1;if(n===`continue`)return()=>2;throw new e(a,`unexpected ${n}`)}let ar=e=>{let t=e.at(-1);return t?t.k===`expr`?[...e.slice(0,-1),{k:`return`,a:[t.a[0].length===1?t.a[0][0]:{k:`tup`,a:[t.a[0]],ln:t.ln}],ln:t.ln}]:t.k===`if`&&t.a[2].length?[...e.slice(0,-1),{k:`if`,a:[t.a[0],ar(t.a[1]),ar(t.a[2])],ln:t.ln}]:e:e},$=/* @__PURE__ */ new Set,or=e=>e.k===`tup`?e.a[0].flatMap(or):e.k===`var`?[e.a[0]]:[];for(let e of g(r.main))e.k===`set`?e.a[0].flatMap(or).forEach(e=>$.add(e)):e.k===`aug`&&or(e.a[0]).forEach(e=>$.add(e));for(let e of i.values())for(let t of g(e.body))(t.k===`set`||t.k===`aug`)&&(t.k===`set`?t.a[0]:[t.a[0]]).flatMap(or).forEach(t=>{!e.locals.has(t)&&!t.includes(`.`)&&$.add(t)});for(let e of i.values())e.slots=/* @__PURE__ */ new Map,e.ps.forEach(t=>e.slots.set(t,e.slots.size));for(let e of i.values())K=e,q.clear(),e.ps.forEach(e=>q.add(e)),$.forEach(t=>{e.locals.has(t)||q.add(t)}),e.code=Q(ar(e.body));K=null,q.clear();let sr=Q(r.main);L.ready?.();try{return sr(G),se(),{code:0}}catch(e){if(se(),e instanceof re)return{code:e.code};if(e instanceof ne)return{code:101,line:m,error:`error in line ${m}: ${e.message}`};if(e instanceof RangeError&&/call stack/i.test(e.message))return{code:101,line:m,error:`error in line ${m}: recursion is too deep for the browser edition`};throw e}}var M={big:`# arbitrary precision integers: Big_int(5), big("123"), + - * // % ** and comparisons, printing
# magnitude: base 10^9, least significant limb first, no leading zeros
struct Big neg d
Big_int(x)=
 r=[]
 n=x<0
 x=abs x
 while x:
  r+=x%1000000000
  x//=1000000000
 Big(n,r)
big(s)=
 s=str s
 n=s.starts("-")
 r=[]
 i=len s
 while i>n:
  r+=int s[max(n,i-9):i]
  i-=9
 bigfix(n,r)
bigfix(n,r)=
 while r and r[-1]==0: pop r
 Big(len r?n:0,r)
magcmp(a,b)=
 if len a!=len b: return len a<len b?-1:1
 for i in len a-1..-1 by -1: if a[i]!=b[i]: return a[i]<b[i]?-1:1
 0
magadd(a,b)=
 if len a<len b: return magadd(b,a)
 r=[i<len a: 0+1000000000]
 c=0
 for i<len b:
  x=a[i]+b[i]+c
  c=x>=1000000000
  r[i]=c?x-1000000000:x
 for i in len b..len a:
  x=a[i]+c
  c=x>=1000000000
  r[i]=c?x-1000000000:x
 if c: r+=1
 r
magsub(a,b)=
 r=[i<len a: 0+1000000000]
 c=0
 for i<len b:
  x=a[i]-b[i]-c
  c=x<0
  r[i]=c?x+1000000000:x
 for i in len b..len a:
  x=a[i]-c
  c=x<0
  r[i]=c?x+1000000000:x
 while r and r[-1]==0: pop r
 r
magmuls(a,m)=
 r=[i<len a: 0+1000000000]
 c=0
 for i<len a:
  x=a[i]*m+c
  c=x//1000000000
  r[i]=x-c*1000000000
 if c: r+=c
 r
magmul(a,b)=
 if len a<len b: return magmul(b,a)
 if len b==0: return b
 if len b==1: return magmuls(a,b[0])
 if len b>=40:
  h=(len a+1)//2
  if len b<=h:
   x=magmul(a[:h],b)
   y=magmul(a[h:],b)
   return magadd(x,magshift(y,h))
  p=magmul(a[h:],b[h:])
  q=magmul(magfix(a[:h]),magfix(b[:h]))
  s=magsub(magsub(magmul(magadd(magfix(a[:h]),a[h:]),magadd(magfix(b[:h]),b[h:])),p),q)
  return magadd(magadd(q,magshift(s,h)),magshift(p,2*h))
 r=[i<len a+len b: 1000000000-1000000000]
 for i<len b:
  c=0
  y=b[i]
  for j<len a:
   x=a[j]*y+r[i+j]+c
   c=x//1000000000
   r[i+j]=x-c*1000000000
  r[i+len a]=c
 while r and r[-1]==0: pop r
 r
magfix(a)=
 while a and a[-1]==0: pop a
 a
magshift(a,n)=len a?[i<n: 0]+a:a
magdivs(a,m)=
 q=[i<len a: 0+1000000000]
 r=0
 for i in len a-1..-1 by -1:
  r=r*1000000000+a[i]
  q[i]=r//m
  r-=q[i]*m
 while q and q[-1]==0: pop q
 q,r
# quotient and remainder of magnitudes (Knuth D)
magdiv(a,b)=
 if len b==0: exit(1//len b)
 if magcmp(a,b)<0: return [0][1:],a
 if len b==1:
  q,r=magdivs(a,b[0])
  return q,(r?[r]:[0][1:])
 if len b>60: return magdivnewton(a,b)
 f=1000000000//(b[-1]+1)
 u=magmuls(a,f)
 v=magmuls(b,f)
 n=len v
 while len u<=len a: u+=0
 q=[i<len u-n: 0+1000000000]
 t=v[-1]
 s=v[-2]
 for j in len u-n-1..-1 by -1:
  x=u[j+n]*1000000000+u[j+n-1]
  g=x//t
  r=x-g*t
  while g>=1000000000 or r<1000000000 and g*s>r*1000000000+u[j+n-2]:
   g-=1
   r+=t
  c=0
  for i<n:
   y=g*v[i]+c
   c=y//1000000000
   z=u[j+i]-(y-c*1000000000)
   if z<0:
    z+=1000000000
    c+=1
   u[j+i]=z
  z=u[j+n]-c
  if z<0:
   g-=1
   c=0
   for i<n:
    y=u[j+i]+v[i]+c
    c=y>=1000000000
    u[j+i]=c?y-1000000000:y
   z+=c
  u[j+n]=max(z,0)
  q[j]=g
 w,z=magdivs(magfix(u),f)
 magfix(q),w
# large divisors: multiply with a reciprocal computed by Newton iteration
magdivnewton(a,b)=
 n=len b
 k=len a-n+1
 if k<n:
  h=n-k-1
  if h>0:
   q,r=magdiv(a[h:],b[h:])
   p=magmul(q,b)
   while magcmp(p,a)>0:
    q=magsub(q,[1])
    p=magsub(p,b)
   r=magsub(a,p)
   while magcmp(r,b)>=0:
    q=magadd(q,[1])
    r=magsub(r,b)
   return q,r
 e=maginv(b,max(k,n)+1)
 q=magmul(a,e)
 q=q[n+max(k,n)+1:]
 p=magmul(q,b)
 while magcmp(p,a)>0:
  q=magsub(q,[1])
  p=magsub(p,b)
 r=magsub(a,p)
 while magcmp(r,b)>=0:
  q=magadd(q,[1])
  r=magsub(r,b)
 q,r
# floor-ish of B^(len b+k)/b, short by a few units at most
maginv(b,k)=
 n=len b
 if k<=50 and n<=50:
  q,r=magdiv(magshift([1],n+k),b)
  return q
 if k<=50:
  h=n-k-2
  if h>0: return maginv(magadd(b[h:],[1]),k)
  q,r=magdivslow(magshift([1],n+k),b)
  return q
 h=k//2+1
 c=n>k+2?b[n-k-2:]:b
 x=maginv(c,h)
 m=len c
 y=magmul(magmul(x,x),c)[m+2*h-k:]
 z=magshift(magmuls(x,2),k-h)
 r=magcmp(z,y)>0?magsub(z,y):z
 r=magcmp(r,[2])>0?magsub(r,[2]):r
 r
magdivslow(a,b)=
 q,r=[0][1:],[0][1:]
 for i in len a-1..-1 by -1:
  r=magfix([a[i]]+r)
  lo=0
  hi=1000000000
  while hi-lo>1:
   m=(lo+hi)//2
   if magcmp(magmuls(b,m),r)<=0: lo=m
   else: hi=m
  if lo: r=magsub(r,magmuls(b,lo))
  q+=lo
 magfix(rev q),r
Big_cmp(a,b)=
 if a.neg!=b.neg: return a.neg?-1:1
 c=magcmp(a.d,b.d)
 a.neg?-c:c
Big_add(a,b)=
 if a.neg==b.neg: return Big(a.neg,magadd(a.d,b.d))
 c=magcmp(a.d,b.d)
 if c==0: return Big(0,[0][1:])
 c>0?Big(a.neg,magsub(a.d,b.d)):Big(b.neg,magsub(b.d,a.d))
Big_sub(a,b)=Big_add(a,Big(len b.d?1-b.neg:0,b.d))
Big_mul(a,b)=len a.d and len b.d?Big(a.neg!=b.neg,magmul(a.d,b.d)):Big(0,[0][1:])
Big_div(a,b)=
 q,r=magdiv(a.d,b.d)
 if a.neg!=b.neg and len r: q=magadd(q,[1])
 bigfix(a.neg!=b.neg,q)
Big_mod(a,b)=
 q,r=magdiv(a.d,b.d)
 if len r and a.neg!=b.neg: r=magsub(b.d,r)
 bigfix(b.neg,r)
Big_pow(a,n)=
 r=Big_int(1)
 while n:
  if n&1: r=Big_mul(r,a)
  n>>=1
  if n: a=Big_mul(a,a)
 r
Big_str(a)=
 if len a.d==0: return "0"
 s=a.neg?"-":""
 s+=str a.d[-1]
 for i in len a.d-2..-1 by -1: s+="{a.d[i]:09}"
 s
`,json:`# j=json text;  j.at("key") j.at(0) by position;  j.k kind: 0 null 1 false 2 true 3 int 4 float 5 string 6 list 7 object
# j.i int, j.f float, j.s string, j.a list of values, j.o list of keys;  str j gives text again
struct J k i f s a o
jnil=J(0,0,0.0,"",[],[])
jpos=0
jsrc=""
json(t)=
 global jpos,jsrc
 jsrc=t
 jpos=0
 v=jval()
 jskip()
 if jpos<len t: jfail()
 v
jfail()=
 "json: syntax error at byte {jpos}"
 exit 1
jskip()=
 global jpos
 while jpos<len jsrc and jsrc[jpos]<=32: jpos+=1
jstr()=
 global jpos
 a=jpos+1
 e=a
 x=0
 while e<len jsrc and jsrc[e]!='"':
  if jsrc[e]=='\\\\':
   x=1
   e+=1
  e+=1
 if e>=len jsrc: jfail()
 jpos=e+1
 s=jsrc[a:e]
 if not x: return s
 r=""
 i=0
 while i<len s:
  c=s[i]
  if c!='\\\\':
   j=i
   while j<len s and s[j]!='\\\\': j+=1
   r+=s[i:j]
   i=j
   continue
  c=s[i+1]
  i+=2
  if c=='u':
   u=jhex s[i:i+4]
   i+=4
   if u>>10==54 and i+6<=len s:
    u=65536+((u&1023)<<10)+(jhex(s[i+2:i+6])&1023)
    i+=6
   if u<128: r+=chr u
   elif u<2048: r+=chr(192|u>>6)+chr(128|u&63)
   elif u<65536: r+=chr(224|u>>12)+chr(128|u>>6&63)+chr(128|u&63)
   else: r+=chr(240|u>>18)+chr(128|u>>12&63)+chr(128|u>>6&63)+chr(128|u&63)
  else: r+=c=='n'?"\\n":c=='t'?"\\t":c=='r'?"\\r":c=='b'?"\\x08":c=='f'?"\\x0c":chr c
 r
jhex(s)=
 r=0
 for c in s: r=r*16+(c<58?c-48:(c|32)-87)
 r
jval()=
 global jpos
 jskip()
 if jpos>=len jsrc: jfail()
 c=jsrc[jpos]
 if c=='"': return J(5,0,0.0,jstr(),nil,nil)
 if c=='[' or c=='{':
  a=[]
  o=[]
  m=c=='{'
  z=c+2
  jpos+=1
  jskip()
  if jsrc[jpos]==z: jpos+=1
  else:
   while 1:
    if m:
     jskip()
     o.push(jstr())
     jskip()
     if jsrc[jpos]!=':': jfail()
     jpos+=1
    a.push(jval())
    jskip()
    c=jsrc[jpos]
    jpos+=1
    if c==z: break
    if c!=',': jfail()
  return J(6+m,0,0.0,"",a,o)
 e=jpos
 d=0
 while e<len jsrc and (jsrc[e]>='0' and jsrc[e]<='9' or jsrc[e] in "+-.eE" or jsrc[e]>='a' and jsrc[e]<='z'):
  if jsrc[e] in ".eE": d=1
  e+=1
 s=jsrc[jpos:e]
 jpos=e
 if s=="true": return J(2,1,1.0,"",nil,nil)
 if s=="false": return J(1,0,0.0,"",nil,nil)
 if s=="null": return jnil
 if d: return J(4,0,float s,"",nil,nil)
 i=int s
 J(3,i,float i,"",nil,nil)
at(j,k)=
 for i,x in j.o: if x==k: return j.a[i]
 jnil
jout=""
jdump(j)=
 global jout
 k=j.k
 if k==5: jout+="{j.s:q}"
 elif k==3: jout+=str j.i
 elif k==4:
  s=str j.f
  jout+=s
  if not '.' in s: jout+=".0"
 elif k<3: jout+=k==0?"null":k==1?"false":"true"
 else:
  jout+=k==6?"[":"{{"
  for i,x in j.a:
   if k==7: jout+=i?",{j.o[i]:q}:":"{j.o[i]:q}:"
   elif i: jout+=","
   jdump x
  jout+=k==6?"]":"}}"
J_str(j)=
 global jout
 jout=""
 jdump j
 jout
`,md5:`# md5 "text"  ->  hex digest
md5(s)=
 K=[i<64: int(abs(sin(i+1.0))*4294967296)]
 R=[7,12,17,22,5,9,14,20,4,11,16,23,6,10,15,21]
 h=[0x67452301,0xefcdab89,0x98badcfe,0x10325476]
 n=len s
 p=u8[(n+8)//64*64+64]
 for i<n: p[i]=s[i]
 p[n]=128
 for i<8: p[len p-8+i]=n*8>>i*8&255
 w=u32[16]
 for o in 0..len p by 64:
  for i<16: w[i]=p[o+i*4]|p[o+i*4+1]<<8|p[o+i*4+2]<<16|p[o+i*4+3]<<24
  a,b,c,d=h[0],h[1],h[2],h[3]
  for i<64:
   if i<16: f,g=d^b&(c^d),i
   elif i<32: f,g=c^d&(b^c),i*5+1&15
   elif i<48: f,g=b^c^d,i*3+5&15
   else: f,g=c^(b|d^0xffffffff),i*7&15
   f=f+a+K[i]+w[g]&0xffffffff
   r=R[i//16*4+i%4]
   a,d,c,b=d,c,b,b+(f<<r|f>>32-r)&0xffffffff
  h[0]=h[0]+a&0xffffffff
  h[1]=h[1]+b&0xffffffff
  h[2]=h[2]+c&0xffffffff
  h[3]=h[3]+d&0xffffffff
 o=""
 for x in h: for i<4: o+="{x>>i*8&255:02x}"
 o
`};for(let e of[`fetch`,`XMLHttpRequest`,`WebSocket`,`WebTransport`,`EventSource`,`importScripts`,`indexedDB`,`caches`,`BroadcastChannel`,`Worker`])Object.defineProperty(self,e,{value:void 0});onmessage=({data:{id:t,src:n,args:r}})=>{let i=``,a=performance.now(),o={},s=e=>{if((i+=e).length>4e4||i.split(`
`).length>400)throw o};try{let e=se(n,{mods:M,args:r,print:s});postMessage({id:t,out:i,ms:performance.now()-a,error:e.error,line:e.line})}catch(n){postMessage(n===o?{id:t,out:i.slice(0,4e4).split(`
`).slice(0,400).join(`
`),ms:performance.now()-a,error:`Stopped: too much output for this page.`}:n instanceof e?{id:t,out:``,syntax:!0,error:n.message,line:n.ln}:{id:t,out:i,error:`The browser edition could not run this program.`})}},postMessage({ready:!0});