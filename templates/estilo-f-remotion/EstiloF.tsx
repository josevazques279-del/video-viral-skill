import React from "react";
import {AbsoluteFill, Audio, staticFile, useCurrentFrame, interpolate, random, Easing} from "remotion";
import words from "./estiloF_words.json";

// ===== ESTILO F · Explainer 2D flat + captions karaoke gris→blanco + caja azul de selección =====
export const F_DUR = 25.6; // s
const SIZES = [6,4,4,4,4,4,3,2,2,3,3,4,2,3,5,1,2,4];
const BOX = new Set(["noé","fútbol","grúas","taladros","martillo","brea","hablarle","todo"]);
const chunks: {w: typeof words; start: number; end: number}[] = [];
(() => { let i = 0; for (const n of SIZES) { const w = words.slice(i, i + n); chunks.push({w, start: w[0].s - 0.05, end: w[w.length-1].e + 0.25}); i += n; } })();

// escenas: [inicio, fin]
const SC = [[0,3.3],[3.3,7.2],[7.2,9.5],[9.5,13.8],[13.8,18.4],[18.4,21.2],[21.2,22.4],[22.4,26]];

const Noe: React.FC<{x:number;y:number;s?:number;prop?:"hammer"|"hat"|"none"|"arms";mouth?:boolean;t:number}> = ({x,y,s=1,prop="none",mouth=false,t}) => {
  const bob = Math.sin(t*4)*4;
  return (
    <g transform={`translate(${x},${y+bob}) scale(${s})`}>
      <path d="M-120 330 L-90 40 Q0 10 90 40 L120 330 Z" fill="#2F5E2E" />
      {[...Array(14)].map((_,i)=><path key={i} d={`M${-80+i*12} ${60+(i%3)*50} l3 30`} stroke="#1E3F1E" strokeWidth="5"/>)}
      <path d="M-34 40 Q0 70 34 40 L28 22 L-28 22Z" fill="#F3E3C0"/>
      <circle cx="0" cy="-30" r="78" fill="#E8B98A"/>
      <path d="M-78 -40 Q-70 -110 0 -112 Q70 -110 78 -40 Q50 -80 0 -78 Q-50 -80 -78 -40Z" fill="#9AA0A6"/>
      <path d="M-62 0 Q-60 90 0 100 Q60 90 62 0 Q40 40 0 36 Q-40 40 -62 0Z" fill="#B9BEC4"/>
      <circle cx="-28" cy="-34" r="16" fill="#fff"/><circle cx="28" cy="-34" r="16" fill="#fff"/>
      <circle cx="-26" cy="-32" r="7" fill="#222"/><circle cx="30" cy="-32" r="7" fill="#222"/>
      <path d="M-46 -62 Q-28 -74 -12 -62M12 -62 Q28 -74 46 -62" stroke="#6b6f74" strokeWidth="6" fill="none"/>
      <ellipse cx="0" cy="-8" rx="9" ry="7" fill="#D79D6E"/>
      {mouth? <ellipse cx="0" cy="28" rx="14" ry="10" fill="#6b2a2a"/> : <path d="M-14 24 Q0 36 14 24" stroke="#6b2a2a" strokeWidth="5" fill="none"/>}
      {prop==="hat" && <g><path d="M-82 -58 Q0 -150 82 -58Z" fill="#F2C94C"/><rect x="-92" y="-62" width="184" height="16" rx="8" fill="#E0B030"/></g>}
      {prop==="hammer" && <g transform="translate(120 120) rotate(-25)"><rect x="-8" y="-20" width="16" height="200" rx="6" fill="#8C582B"/><rect x="-50" y="-48" width="100" height="44" rx="6" fill="#7b8087"/><path d="M-100 150 l40 -60" stroke="#E8B98A" strokeWidth="26" strokeLinecap="round"/></g>}
      {prop==="arms" && <g stroke="#E8B98A" strokeWidth="28" strokeLinecap="round"><path d="M-90 120 L-150 20"/><path d="M90 120 L150 20"/></g>}
    </g>
  );
};

const Grass: React.FC<{y:number}> = ({y}) => (
  <g>
    <rect x="0" y={y} width="1080" height={1920-y} fill="url(#grass)"/>
    {[...Array(60)].map((_,i)=>{const gx=random("g"+i)*1080, gy=y+30+random("h"+i)*(1920-y-60); return <path key={i} d={`M${gx} ${gy} l-6 -22 M${gx} ${gy} l0 -26 M${gx} ${gy} l7 -22`} stroke="#6FA84A" strokeWidth="4" strokeLinecap="round"/>;})}
  </g>
);
const Defs = () => (
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#1E4C9C"/><stop offset="1" stopColor="#CFE6F5"/></linearGradient>
    <linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#1F1247"/><stop offset=".6" stopColor="#B83B35"/><stop offset="1" stopColor="#F49E4C"/></linearGradient>
    <linearGradient id="grass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#4E7A34"/><stop offset="1" stopColor="#2F5E2E"/></linearGradient>
    <linearGradient id="wood" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#9C683D"/><stop offset="1" stopColor="#6A4224"/></linearGradient>
    <radialGradient id="sun" cx=".5" cy=".5" r=".5"><stop offset="0" stopColor="#FFF6C8"/><stop offset="1" stopColor="#FFF6C800"/></radialGradient>
    <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#FFF3B0" stopOpacity=".95"/><stop offset="1" stopColor="#FFF3B0" stopOpacity=".15"/></linearGradient>
  </defs>
);
const Hills: React.FC = () => (
  <g><path d="M0 1000 Q200 860 420 960 T820 930 T1080 980 V1100 H0Z" fill="#5BA3B8"/><path d="M0 1060 Q260 940 520 1030 T1080 1020 V1120 H0Z" fill="#2E7D6A"/></g>
);
const Ark: React.FC<{x:number;y:number;w:number;t?:number}> = ({x,y,w}) => (
  <g transform={`translate(${x},${y})`}>
    <path d={`M0 0 H${w} Q${w-40} 150 ${w-160} 160 H160 Q40 150 0 0Z`} fill="url(#wood)"/>
    {[...Array(6)].map((_,i)=><path key={i} d={`M0 ${i*26} H${w}`} stroke="#5a3820" strokeWidth="3" opacity=".5"/>)}
    {[...Array(Math.floor(w/22))].map((_,i)=><path key={i} d={`M${i*22+6} 0 l8 -50 l8 50`} fill="#7a4d2a"/>)}
  </g>
);
const Crane: React.FC = () => (
  <g stroke="#F2A81D" strokeWidth="10" fill="none">
    <path d="M300 900 V380 M360 900 V380 M300 420 L360 480 M300 480 L360 540 M300 540 L360 600 M300 600 L360 660 M300 660 L360 720 M300 720 L360 780"/>
    <path d="M200 380 H640 M330 380 V330 L200 380 M330 330 L640 380"/>
    <rect x="170" y="360" width="40" height="40" fill="#777" stroke="none"/><path d="M590 380 V520" strokeWidth="4"/><rect x="580" y="520" width="20" height="20" fill="#333" stroke="none"/>
  </g>
);
const RedX: React.FC<{cx:number;cy:number;r:number;p:number}> = ({cx,cy,r,p}) => (
  <g stroke="#D92B2B" strokeWidth="38" strokeLinecap="round" opacity={Math.min(1,p*3)}>
    <path d={`M${cx-r} ${cy-r} L${cx-r+2*r*Math.min(1,p*2)} ${cy-r+2*r*Math.min(1,p*2)}`}/>
    <path d={`M${cx+r} ${cy-r} L${cx+r-2*r*Math.max(0,Math.min(1,p*2-0.5))} ${cy-r+2*r*Math.max(0,Math.min(1,p*2-0.5))}`}/>
  </g>
);
const Rain: React.FC<{t:number}> = ({t}) => (
  <g stroke="#cfe0ff" strokeWidth="3" opacity=".5">
    {[...Array(90)].map((_,i)=>{const x=random("rx"+i)*1200-60; const y=((random("ry"+i)*2000)+t*1400)%2000-40; return <path key={i} d={`M${x} ${y} l-14 44`}/>;})}
  </g>
);
const Sparks: React.FC<{t:number}> = ({t}) => (
  <g>{[...Array(40)].map((_,i)=>{const a=random("a"+i)*Math.PI*2, sp=200+random("s"+i)*500; const r=sp*t; return <circle key={i} cx={540+Math.cos(a)*r} cy={1250+Math.sin(a)*r} r={Math.max(0,10-t*10)} fill="#F5D89A" opacity={Math.max(0,1-t*1.5)}/>;})}</g>
);

const Caption: React.FC<{t:number}> = ({t}) => {
  const c = chunks.find(c => t >= c.start && t < c.end);
  if (!c) return null;
  const pop = interpolate(t, [c.start, c.start+0.12], [0.92,1], {extrapolateRight:"clamp", easing: Easing.out(Easing.cubic)});
  return (
    <div style={{position:"absolute",left:60,right:60,top:330,display:"flex",flexWrap:"wrap",justifyContent:"center",gap:"6px 22px",transform:`scale(${pop})`,fontFamily:"Montserrat, Inter, 'DejaVu Sans', sans-serif",fontWeight:800,fontSize:72,lineHeight:1.25,textShadow:"0 3px 10px rgba(0,0,0,.45)"}}>
      {c.w.map((x,i) => {
        const active = t >= x.s; const key = BOX.has(x.t.toLowerCase().replace(/[.,¿?]/g,"")) && t >= x.s && t < x.e + 0.6;
        const H = (st:React.CSSProperties) => <span style={{position:"absolute",width:16,height:16,background:"#fff",border:"3px solid #2F6FED",boxSizing:"border-box",...st}}/>;
        return (
          <span key={i} style={{position:"relative",padding:"0 8px",color:active?"#fff":"rgba(255,255,255,0.45)",background:key?"rgba(47,111,237,.2)":"transparent",border:key?"4px solid #2F6FED":"4px solid transparent"}}>
            {x.t}
            {key && <>{H({left:-10,top:-10})}{H({right:-10,top:-10})}{H({left:-10,bottom:-10})}{H({right:-10,bottom:-10})}{H({left:"50%",marginLeft:-8,top:-10})}{H({left:"50%",marginLeft:-8,bottom:-10})}
              <span style={{position:"absolute",left:"50%",top:-44,width:4,height:34,background:"#2F6FED",marginLeft:-2}}/>{H({left:"50%",marginLeft:-8,top:-56,borderRadius:8})}</>}
          </span>
        );
      })}
    </div>
  );
};

export const EstiloF: React.FC = () => {
  const f = useCurrentFrame(); const t = f/30;
  const si = SC.findIndex(([a,b]) => t>=a && t<b); const [a,b] = SC[Math.max(0,si)];
  const lt = t - a; const zoom = 1 + 0.06*(lt/(b-a));
  const scene = () => { switch (Math.max(0,si)) {
    case 0: return (<g><rect width="1080" height="1920" fill="url(#dusk)"/><Hills/><Grass y={1100}/>
      <g transform="translate(540,1200)"><rect x="-220" y="-380" width="440" height="560" rx="14" fill="#6A4224"/><rect x="-150" y="-300" width="300" height="480" rx="10" fill="#FCE883"/><ellipse cx="0" cy="-60" rx="320" ry="420" fill="url(#sun)" opacity=".6"/></g>
      <Noe x={540} y={1330} s={0.9} prop="none" mouth t={t}/><Rain t={t}/></g>);
    case 1: { const p = interpolate(lt,[0,1.2],[0,1],{extrapolateRight:"clamp"});
      return (<g><rect width="1080" height="1920" fill="url(#sky)"/><Hills/><Grass y={1100}/>
        <rect x="80" y="1250" width="920" height="420" rx="10" fill="#4FA02F" stroke="#fff" strokeWidth="8" opacity=".95"/><line x1="540" y1="1250" x2="540" y2="1670" stroke="#fff" strokeWidth="8"/><circle cx="540" cy="1460" r="70" fill="none" stroke="#fff" strokeWidth="8"/>
        <Ark x={-1200+ p*1280} y={1000} w={1100}/><text x="540" y="1790" fontSize="110" fontWeight="900" fill="#F2C94C" stroke="#222" strokeWidth="6" paintOrder="stroke" textAnchor="middle" opacity={p}>135 m</text>
        <Noe x={880} y={1520} s={0.7} t={t} prop="hat"/></g>); }
    case 2: return (<g><rect width="1080" height="1920" fill="#1A56B0"/>
      {[...Array(28)].map((_,i)=><path key={i} d={`M${i*40} 0 V1920`} stroke="#fff" strokeOpacity=".12" strokeWidth="2"/>)}{[...Array(48)].map((_,i)=><path key={i} d={`M0 ${i*40} H1080`} stroke="#fff" strokeOpacity=".12" strokeWidth="2"/>)}
      <text x="540" y="720" fontSize="70" fontWeight="800" fill="#fff" textAnchor="middle" letterSpacing="6">ARCA · PLANO</text>
      <g stroke="#fff" strokeWidth="6" fill="none"><rect x={160} y={1000} width={interpolate(lt,[0.2,1.4],[0,760],{extrapolateRight:"clamp"})} height="220"/></g>
      <text x="540" y="1130" fontSize="100" fontWeight="900" fill="#F2C94C" textAnchor="middle" stroke="#222" strokeWidth="5" paintOrder="stroke" opacity={interpolate(lt,[1,1.5],[0,1],{extrapolateRight:"clamp"})}>300 CODOS</text>
      <Noe x={860} y={1560} s={0.7} t={t} prop="hat"/></g>);
    case 3: { const px = interpolate(lt,[1.2,2.0],[0,1],{extrapolateRight:"clamp",extrapolateLeft:"clamp"}); const px2 = interpolate(lt,[2.6,3.4],[0,1],{extrapolateRight:"clamp",extrapolateLeft:"clamp"});
      return (<g><rect width="1080" height="1920" fill="url(#sky)"/><ellipse cx="760" cy="900" rx="260" ry="200" fill="url(#sun)"/><Hills/><Crane/><RedX cx={330} cy={640} r={170} p={px}/>
        <Ark x={-40} y={1000} w={1160}/><Grass y={1180}/>
        <g transform="translate(780,760)"><rect x="-40" y="-30" width="140" height="60" rx="12" fill="#e05a2b"/><rect x="100" y="-12" width="110" height="24" fill="#aaa"/><rect x="-20" y="30" width="30" height="90" fill="#333"/></g><RedX cx={880} cy={780} r={130} p={px2}/>
        <Noe x={540} y={1450} s={0.8} t={t} prop="hammer"/></g>); }
    case 4: return (<g><rect width="1080" height="1920" fill="#8C582B"/>{[...Array(14)].map((_,i)=><path key={i} d={`M0 ${i*140} H1080`} stroke="#5a3820" strokeWidth="5"/>)}
      <g transform={`translate(540,${1000+Math.sin(t*3)*8})`}><path d="M-170 -60 H170 L150 220 Q0 260 -150 220Z" fill="#222"/><ellipse cx="0" cy="-60" rx="170" ry="40" fill="#111"/><path d="M-170 -60 Q0 -150 170 -60" stroke="#333" strokeWidth="14" fill="none"/></g>
      <rect x="260" y="1380" width="560" height="150" rx="75" fill="#D9A15F" stroke="#5a3820" strokeWidth="8"/><text x="540" y="1486" fontSize="96" fontWeight="900" fill="#3b2412" textAnchor="middle">BREA</text>
      <Noe x={540} y={1660} s={0.6} t={t} prop="hat"/></g>);
    case 5: return (<g><rect width="1080" height="1920" fill="url(#dusk)"/><rect x="90" y="760" width="900" height="720" rx="30" fill="#F6EEDC" stroke="#8C582B" strokeWidth="14"/><line x1="540" y1="770" x2="540" y2="1470" stroke="#cdbf9e" strokeWidth="6"/>
      <text x="300" y="900" fontSize="52" fontWeight="800" fill="#444" textAnchor="middle">GÉNESIS 6</text>
      <text x="750" y="1000" fontSize="46" fontWeight="700" fill="#222" textAnchor="middle">22 Y lo hizo así Noé;</text><text x="750" y="1070" fontSize="46" fontWeight="700" fill="#222" textAnchor="middle">hizo conforme a todo</text><text x="750" y="1140" fontSize="46" fontWeight="700" fill="#222" textAnchor="middle">lo que Dios le mandó.</text>
      <rect x="590" y="1150" width={interpolate(lt,[1.2,2.4],[0,320],{extrapolateRight:"clamp",extrapolateLeft:"clamp"})} height="16" fill="#F2C94C" opacity=".85"/></g>);
    case 6: return (<g><rect width="1080" height="1920" fill="url(#sky)"/><Hills/><Grass y={1100}/><Ark x={-40} y={900} w={1160}/><Noe x={540} y={1450} s={0.9} t={t} prop="arms" mouth/><Sparks t={lt}/></g>);
    default: { const bw = interpolate(lt,[0,1],[0,1],{extrapolateRight:"clamp"});
      return (<g><rect width="1080" height="1920" fill="#0E1530"/>{[...Array(60)].map((_,i)=><circle key={i} cx={random("x"+i)*1080} cy={random("y"+i)*1100} r={2+random("r"+i)*3} fill="#fff" opacity={0.4+0.6*Math.abs(Math.sin(t*2+i))}/>)}
        <Grass y={1450}/><path d={`M${540-90*bw-60} 0 H${540+90*bw+60} L${540+200*bw} 1500 H${540-200*bw} Z`} fill="url(#beam)" opacity={bw}/>
        <Noe x={540} y={1560} s={0.85} t={t} prop="none" mouth/></g>); }
  }};
  return (
    <AbsoluteFill style={{background:"#000"}}>
      <Audio src={staticFile("estiloF.mp3")}/>
      <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{position:"absolute"}} fontFamily="Montserrat, Inter, DejaVu Sans, sans-serif">
        <Defs/>
        <g transform={`translate(540 960) scale(${zoom}) translate(-540 -960)`}>{scene()}</g>
        <rect width="1080" height="1920" fill="#000" opacity={interpolate(lt,[0,0.08],[0.5,0],{extrapolateRight:"clamp"})}/>
        </svg>
        <Caption t={t}/>
    </AbsoluteFill>
  );
};
