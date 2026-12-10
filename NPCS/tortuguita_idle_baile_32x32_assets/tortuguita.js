const TurtleSprites=(()=>{
const hex=["000000","132e48","226c48","429853","79b94e","a8d16d","f8edc5","226594","71b5d8","c2e5ed","93681f","bf9135","e6b64d","f7d67b","165f62","258b7e","4bad99","244a51","fff8df"];
const pal=hex.map(s=>[0,2,4].map(i=>parseInt(s.slice(i,i+2),16)));
const blank=(w=32,h=32)=>({w,h,p:new Uint8Array(w*h)});
function px(a,x,y,c){if(x>=0&&y>=0&&x<a.w&&y<a.h)a.p[y*a.w+x]=c}
function rect(a,x0,y0,x1,y1,c){for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++)px(a,x,y,c)}
function line(a,x0,y0,x1,y1,c,w=1){let dx=Math.abs(x1-x0),sx=x0<x1?1:-1,dy=-Math.abs(y1-y0),sy=y0<y1?1:-1,e=dx+dy;
for(;;){const r=Math.floor(w/2);rect(a,x0-r,y0-r,x0+w-r-1,y0+w-r-1,c);if(x0===x1&&y0===y1)break;let e2=2*e;if(e2>=dy){e+=dy;x0+=sx}if(e2<=dx){e+=dx;y0+=sy}}}
function poly(a,pts,c,edge=1){let xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);
for(let y=Math.min(...ys);y<=Math.max(...ys);y++)for(let x=Math.min(...xs);x<=Math.max(...xs);x++){let inside=false;for(let i=0,j=pts.length-1;i<pts.length;j=i++){let [xi,yi]=pts[i],[xj,yj]=pts[j];if((yi>y+.5)!==(yj>y+.5)&&(x+.5)<(xj-xi)*(y+.5-yi)/(yj-yi)+xi)inside=!inside}if(inside)px(a,x,y,c)}
if(edge!==null)for(let i=0;i<pts.length;i++){let p=pts[i],q=pts[(i+1)%pts.length];line(a,...p,...q,edge)}}
function ellipse(a,x0,y0,x1,y1,c){let cx=(x0+x1)/2,cy=(y0+y1)/2,rx=(x1-x0+1)/2,ry=(y1-y0+1)/2;for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++)if(((x-cx)/rx)**2+((y-cy)/ry)**2<=1)px(a,x,y,c)}
function paste(dst,src,dx=0,dy=0){for(let y=0;y<src.h;y++)for(let x=0;x<src.w;x++){let c=src.p[y*src.w+x];if(c)px(dst,x+dx,y+dy,c)}}
function limb(a,pts){for(let i=1;i<pts.length;i++){line(a,...pts[i-1],...pts[i],1,5);line(a,...pts[i-1],...pts[i],3,3)}}
function foot(a,x,y){poly(a,[[x,y-3],[x+3,y-3],[x+4,y-1],[x+5,y],[x+5,y+1],[x-1,y+1],[x-1,y]],4);line(a,x,y,x+3,y,5);px(a,x+1,y+1,1);px(a,x+3,y+1,1)}
function hand(a,x,y,wave=false){ellipse(a,x-2,y-1,x+1,y+2,1);ellipse(a,x-1,y,x,y+1,4);if(wave){line(a,x-1,y-2,x-1,y,1,3);line(a,x-1,y-2,x-1,y,4);px(a,x+1,y,5)}else px(a,x-1,y,5)}
function head(){let a=blank();
poly(a,[[15,2],[19,1],[22,2],[24,4],[25,7],[26,9],[25,12],[23,13],[20,13],[18,12],[17,14],[17,18],[14,18],[13,16],[13,12],[12,10],[11,8],[11,5],[13,3]],4);
poly(a,[[13,9],[14,12],[14,16],[15,17],[16,17],[16,18],[14,18],[13,16]],3,null);
line(a,14,3,18,2,5);line(a,20,3,22,4,5);
line(a,11,7,14,5,1,3);line(a,11,7,14,5,7);
ellipse(a,13,3,21,11,1);ellipse(a,14,4,20,10,6);ellipse(a,15,5,19,9,7);ellipse(a,15,5,18,9,8);
rect(a,18,6,19,8,1);px(a,18,6,18);px(a,17,8,9);
ellipse(a,21,4,25,10,1);ellipse(a,22,5,24,9,6);line(a,23,6,23,8,8);px(a,24,7,1);px(a,23,6,18);
line(a,20,6,22,6,6);line(a,19,11,21,12,17);line(a,21,12,23,12,17);px(a,24,11,17);
return a}
const HEAD=head();
function shell(){let a=blank();
poly(a,[[10,17],[14,17],[18,19],[19,24],[16,27],[10,28],[7,26],[6,23],[7,19]],14);
poly(a,[[9,18],[12,18],[11,21],[7,23],[7,21]],16,null);
poly(a,[[7,24],[11,22],[12,26],[10,27],[8,26]],15,null);
line(a,12,18,13,22,1);line(a,8,23,13,22,1);line(a,13,22,16,26,1);
poly(a,[[15,18],[19,18],[21,20],[22,23],[22,25],[20,27],[16,28],[12,26],[11,23],[12,20]],12);
poly(a,[[12,22],[14,20],[15,20],[13,23],[14,26],[16,27],[14,27],[12,25]],11,null);
line(a,17,19,18,24,1);line(a,13,22,21,22,1);line(a,14,25,21,25,1);line(a,18,25,17,27,1);
line(a,15,19,17,19,13);line(a,19,20,20,21,13);
return a}
const SHELL=shell();
function turtle(mode,f){let a=blank(),dance=mode==="baile";
let sx=dance?[0,-1,-1,-1,-1,0,0,0,0,1,1,1,1,0,0,0][f]:0;
let by=dance?[0,1,0,-1,0,1,0,0][f%8]:[0,0,0,-1,-1,0,0,0][f];
let lx=0,ly=0,rx=0,ry=0;
if(dance&&f<8){lx=[0,-1,-2,-2,-2,-1,0,0][f];ly=[0,0,-1,-2,0,0,0,0][f]}
if(dance&&f>=8){rx=[0,1,2,2,2,1,0,0][f-8];ry=[0,0,-1,-2,0,0,0,0][f-8]}
limb(a,[[13+sx,25+by],[12+lx,27+Math.min(0,ly)],[12+lx,29+ly]]);
limb(a,[[19+sx,25+by],[20+rx,27+Math.min(0,ry)],[20+rx,29+ry]]);
foot(a,10+lx,29+ly);foot(a,18+rx,29+ry);
let left,right;
if(dance){let lift=[0,1,2,3,2,1,0,0][f%8];
left=[[10+sx,20+by],[6+sx,23+by],[4+sx,21-(f>=8?lift:0)]];
right=[[21+sx,20+by],[25+sx,23+by],[28+sx,21-(f<8?lift:0)]];
}else{left=[[10,20+by],[8,23+by],[9,25+by]];right=[[21,20+by],[24,22+by],[27,19+[0,0,-1,-1,0,0,0,0][f]]]}
limb(a,left);limb(a,right);
poly(a,[[8+sx,24+by],[5+sx,26+by],[8+sx,27+by],[11+sx,26+by]],3);
paste(a,SHELL,sx,by);
let lag=dance?[0,0,0,0,-1,0,0,0,0,0,0,0,1,0,0,0][f]:0;
paste(a,HEAD,sx+lag,by);
hand(a,...left[left.length-1]);hand(a,...right[right.length-1],!dance);
return a}
function sheet(frames){let a=blank(128,32*Math.ceil(frames.length/4));frames.forEach((f,i)=>paste(a,f,(i%4)*32,Math.floor(i/4)*32));return a}
function scale(a,s){let out=blank(a.w*s,a.h*s);for(let y=0;y<out.h;y++)for(let x=0;x<out.w;x++)out.p[y*out.w+x]=a.p[Math.floor(y/s)*a.w+Math.floor(x/s)];return out}
function bytes(...arr){let n=arr.reduce((n,a)=>n+a.length,0),r=new Uint8Array(n),o=0;for(let a of arr){r.set(a,o);o+=a.length}return r}
function ascii(s){return Uint8Array.from(s,c=>c.charCodeAt(0))}
function utf8(s){let a=[];for(let ch of s){let c=ch.codePointAt(0);if(c<128)a.push(c);else if(c<2048)a.push(192|(c>>6),128|(c&63));else if(c<65536)a.push(224|(c>>12),128|((c>>6)&63),128|(c&63));else a.push(240|(c>>18),128|((c>>12)&63),128|((c>>6)&63),128|(c&63))}return new Uint8Array(a)}
const u32=n=>new Uint8Array([(n>>>24)&255,(n>>>16)&255,(n>>>8)&255,n&255]);
const le16=n=>new Uint8Array([n&255,(n>>>8)&255]);
const le32=n=>new Uint8Array([n&255,(n>>>8)&255,(n>>>16)&255,(n>>>24)&255]);
const CT=Array.from({length:256},(_,i)=>{let c=i;for(let j=0;j<8;j++)c=(c&1)?0xedb88320^(c>>>1):c>>>1;return c>>>0});
function crc(a){let c=0xffffffff;for(let x of a)c=CT[(c^x)&255]^(c>>>8);return(c^0xffffffff)>>>0}
function chunk(s,a){let t=ascii(s);return bytes(u32(a.length),t,a,u32(crc(bytes(t,a))))}
function png(a){let raw=new Uint8Array((a.w+1)*a.h);for(let y=0;y<a.h;y++)raw.set(a.p.slice(y*a.w,(y+1)*a.w),y*(a.w+1)+1);
let z=[new Uint8Array([120,1])];for(let i=0;i<raw.length;i+=65535){let d=raw.slice(i,i+65535),n=d.length;z.push(new Uint8Array([i+n===raw.length?1:0]),le16(n),le16(65535-n),d)}
let aa=1,bb=0;for(let v of raw){aa=(aa+v)%65521;bb=(bb+aa)%65521}z.push(u32(((bb<<16)|aa)>>>0));
return bytes(new Uint8Array([137,80,78,71,13,10,26,10]),chunk("IHDR",bytes(u32(a.w),u32(a.h),new Uint8Array([8,3,0,0,0]))),chunk("PLTE",new Uint8Array(pal.flat())),chunk("tRNS",new Uint8Array([0])),chunk("IDAT",bytes(...z)),chunk("IEND",new Uint8Array()))}
function gif(frames,ms){let out=[ascii("GIF89a"),le16(frames[0].w),le16(frames[0].h),new Uint8Array([244,0,0])],p=new Uint8Array(96);p.set(pal.flat());out.push(p,new Uint8Array([33,255,11]),ascii("NETSCAPE2.0"),new Uint8Array([3,1,0,0,0]));
for(let a of frames){out.push(new Uint8Array([33,249,4,9]),le16(ms/10),new Uint8Array([0,0,44]),le16(0),le16(0),le16(a.w),le16(a.h),new Uint8Array([0,5]));
let data=[],v=0,bits=0;function code(c){v|=c<<bits;bits+=6;while(bits>=8){data.push(v&255);v>>>=8;bits-=8}}
for(let i=0;i<a.p.length;i+=8){code(32);for(let j=i;j<Math.min(i+8,a.p.length);j++)code(a.p[j])}code(33);if(bits)data.push(v&255);
for(let i=0;i<data.length;i+=255){let d=data.slice(i,i+255);out.push(new Uint8Array([d.length]),new Uint8Array(d))}out.push(new Uint8Array([0]))}
out.push(new Uint8Array([59]));return bytes(...out)}
function b64(a){const t="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";let s="";for(let i=0;i<a.length;i+=3){let n=(a[i]<<16)|((a[i+1]||0)<<8)|(a[i+2]||0);s+=t[(n>>>18)&63]+t[(n>>>12)&63]+(i+1<a.length?t[(n>>>6)&63]:"=")+(i+2<a.length?t[n&63]:"=")}return s}
function zip(files){let out=[],central=[],offset=0;for(let [name,data] of Object.entries(files)){let fn=utf8(name),c=crc(data),hdr=bytes(le32(0x04034b50),le16(20),le16(0),le16(0),le16(0),le16(0),le32(c),le32(data.length),le32(data.length),le16(fn.length),le16(0),fn);out.push(hdr,data);
central.push(bytes(le32(0x02014b50),le16(20),le16(20),le16(0),le16(0),le16(0),le16(0),le32(c),le32(data.length),le32(data.length),le16(fn.length),le16(0),le16(0),le16(0),le16(0),le32(0),le32(offset),fn));offset+=hdr.length+data.length}
let cd=bytes(...central),n=central.length;return bytes(...out,cd,le32(0x06054b50),le16(0),le16(0),le16(n),le16(n),le32(cd.length),le32(offset),le16(0))}
return{blank,pal,turtle,sheet,scale,png,gif,zip,b64,utf8,crc,bytes}
})();
if(typeof module!=="undefined")module.exports=TurtleSprites;