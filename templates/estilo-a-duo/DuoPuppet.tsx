import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  interpolate,
  random,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import tl from "./duo_timeline.json";
import motion from "./duo_motion.json";

export const DUO_PUPPET_DUR = tl.dur;

const ASSETS = {
  bg: staticFile("duo_puppet/bg_desk.jpg"),
  claude: staticFile("duo_puppet/claude.png"),
  humanIdle: staticFile("duo_puppet/human_idle_nomouth.png"),
  humanShock: staticFile("duo_puppet/human_shock_nomouth.png"),
  humanLaugh: staticFile("duo_puppet/human_laugh.png"),
};

type Word = { t: string; s: number; e: number };
type Line = {
  idx: number;
  speaker: string;
  shot: string;
  text: string;
  start: number;
  end: number;
  words: Word[];
};

const LINES = tl.lines as Line[];

// Build 3-4 word karaoke caption chunks with generous spacing
const CHUNKS: { speaker: string; start: number; end: number; words: Word[] }[] = [];
for (const line of LINES) {
  const ws = line.words;
  for (let i = 0; i < ws.length; i += 4) {
    const slice = ws.slice(i, i + 4);
    const nextStart = i + 4 < ws.length ? ws[i + 4].s : line.end + 0.15;
    CHUNKS.push({
      speaker: line.speaker,
      start: Math.max(0, slice[0].s - 0.04),
      end: Math.min(nextStart, slice[slice.length - 1].e + 0.25),
      words: slice,
    });
  }
}

const HUD_CONFIG: Record<number, { label: string; bg: string; border: string; text: string }> = {
  1: { label: "⚡ REFACTOR: 47 ARCHIVOS · DB MIGRATION", bg: "rgba(22,16,38,0.90)", border: "#E88D67", text: "#FFE4D6" },
  2: { label: "🚨 ALERTA: 47 ARCHIVOS MODIFICADOS", bg: "rgba(128,16,16,0.92)", border: "#EF4444", text: "#FFFFFF" },
  3: { label: "🚀 TESTS OK · PUSH A PRODUCCIÓN", bg: "rgba(14,48,36,0.92)", border: "#34D399", text: "#D1FAE5" },
  5: { label: "✅ DEPLOYED · BOTÓN AZUL LISTO", bg: "rgba(12,68,42,0.94)", border: "#4ADE80", text: "#FFFFFF" },
};

// ===== Real Rhubarb Lip-Sync 3D Clay-Shaded Mouth Visemes (X, A, B, C, D, E, F, G, H) =====
const RhubarbMouth: React.FC<{ viseme: string; shocked?: boolean }> = ({ viseme, shocked }) => {
  // SVG viewBox 100x70 centered at (50, 35)
  const v = viseme || "X";
  const stroke = "#6E3526";
  const cavity = "#4A1816";
  const tongue = "#E2746A";

  if (v === "X" || v === "A") {
    // Closed smile (or tense frown when shocked)
    return (
      <svg viewBox="0 0 100 70" style={{ width: "100%", height: "100%", overflow: "visible" }}>
        {shocked ? (
          <path d="M24 42 Q50 28 76 42" stroke={stroke} strokeWidth="6.5" fill="none" strokeLinecap="round" />
        ) : (
          <path d="M22 32 Q50 48 78 32" stroke={stroke} strokeWidth="6.5" fill="none" strokeLinecap="round" />
        )}
      </svg>
    );
  }
  if (v === "B" || v === "G") {
    // Slightly parted / wide teeth (E, I, K, S, T)
    return (
      <svg viewBox="0 0 100 70" style={{ width: "100%", height: "100%", overflow: "visible" }}>
        <rect x="20" y="24" width="60" height="22" rx="11" fill={cavity} stroke={stroke} strokeWidth="4" />
        <rect x="24" y="25" width="52" height="9" rx="4" fill="#FFFDF9" />
      </svg>
    );
  }
  if (v === "C" || v === "H") {
    // Medium open talking mouth (E, EH, L)
    return (
      <svg viewBox="0 0 100 70" style={{ width: "100%", height: "100%", overflow: "visible" }}>
        <path d="M18 24 Q50 20 82 24 Q82 54 50 56 Q18 54 18 24 Z" fill={cavity} stroke={stroke} strokeWidth="4" />
        <path d="M24 25 H76 V33 Q50 35 24 33 Z" fill="#FFFDF9" />
        <ellipse cx="50" cy="49" rx="20" ry="7" fill={tongue} />
      </svg>
    );
  }
  if (v === "D") {
    // Wide open AH / yelling mouth
    return (
      <svg viewBox="0 0 100 70" style={{ width: "100%", height: "100%", overflow: "visible" }}>
        <path d="M14 18 Q50 14 86 18 Q86 62 50 64 Q14 62 14 18 Z" fill={cavity} stroke={stroke} strokeWidth="4.5" />
        <path d="M22 19 H78 V29 Q50 31 22 29 Z" fill="#FFFDF9" />
        <ellipse cx="50" cy="54" rx="24" ry="9" fill={tongue} />
      </svg>
    );
  }
  if (v === "E") {
    // Rounded O mouth
    return (
      <svg viewBox="0 0 100 70" style={{ width: "100%", height: "100%", overflow: "visible" }}>
        <ellipse cx="50" cy="36" rx="22" ry="23" fill={cavity} stroke={stroke} strokeWidth="4.5" />
        <ellipse cx="50" cy="49" rx="13" ry="7" fill={tongue} />
      </svg>
    );
  }
  // F: puckered U / W / OO
  return (
    <svg viewBox="0 0 100 70" style={{ width: "100%", height: "100%", overflow: "visible" }}>
      <ellipse cx="50" cy="36" rx="15" ry="15" fill={cavity} stroke={stroke} strokeWidth="4.5" />
      <ellipse cx="50" cy="43" rx="8" ry="4" fill={tongue} />
    </svg>
  );
};

// ===== Animated Monitor Overlay (perspective-matched to iMac in bg_desk.jpg) =====
const MonitorOverlay: React.FC<{ mode: "code" | "alert" | "success"; t: number }> = ({ mode, t }) => {
  if (mode === "code") {
    // Subtle live scanning highlight bar over the dark code
    const scanY = (t * 95) % 240;
    return (
      <div
        style={{
          position: "absolute",
          left: 256,
          top: 758,
          width: 342,
          height: 295,
          transform: "perspective(750px) rotateY(14deg) skewY(-3.5deg)",
          overflow: "hidden",
          pointerEvents: "none",
          borderRadius: 4,
        }}
      >
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            top: scanY,
            height: 28,
            background: "linear-gradient(180deg, rgba(56,189,248,0) 0%, rgba(56,189,248,0.22) 50%, rgba(56,189,248,0) 100%)",
          }}
        />
      </div>
    );
  }

  if (mode === "alert") {
    const pulse = 0.72 + 0.25 * Math.abs(Math.sin(t * 11));
    return (
      <div
        style={{
          position: "absolute",
          left: 256,
          top: 758,
          width: 342,
          height: 295,
          transform: "perspective(750px) rotateY(14deg) skewY(-3.5deg)",
          background: `rgba(185, 24, 24, ${pulse})`,
          borderRadius: 4,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          color: "#FFF",
          fontFamily: "'Liberation Sans', 'DejaVu Sans', sans-serif",
          boxShadow: "0 0 70px rgba(239,68,68,0.85)",
          pointerEvents: "none",
        }}
      >
        <div style={{ fontSize: 54, fontWeight: 900, lineHeight: 1 }}>47</div>
        <div style={{ fontSize: 22, fontWeight: 900, letterSpacing: 1 }}>ARCHIVOS</div>
        <div style={{ fontSize: 16, fontWeight: 700, opacity: 0.9, marginTop: 6 }}>MODIFICADOS</div>
      </div>
    );
  }

  // success
  return (
    <div
      style={{
        position: "absolute",
        left: 256,
        top: 758,
        width: 342,
        height: 295,
        transform: "perspective(750px) rotateY(14deg) skewY(-3.5deg)",
        background: "linear-gradient(135deg, #16A34A 0%, #22C55E 100%)",
        borderRadius: 4,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        color: "#FFF",
        fontFamily: "'Liberation Sans', 'DejaVu Sans', sans-serif",
        boxShadow: "0 0 70px rgba(34,197,94,0.8)",
        pointerEvents: "none",
      }}
    >
      <svg width="96" height="96" viewBox="0 0 100 100">
        <circle cx="50" cy="50" r="42" fill="rgba(255,255,255,0.22)" />
        <path d="M28 52 L44 68 L74 34" stroke="#FFF" strokeWidth="11" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <div style={{ fontSize: 24, fontWeight: 900, letterSpacing: 1.5, marginTop: 8 }}>DEPLOYED</div>
    </div>
  );
};

export const DuoPuppet: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  // Determine active dialogue line
  let activeLine = LINES[0];
  for (const l of LINES) {
    if (t >= l.start - 0.12) activeLine = l;
  }
  const lineStart = activeLine.idx === 0 ? 0 : activeLine.start - 0.12;
  const lt = Math.max(0, t - lineStart);

  // Frame-accurate Rhubarb viseme & RMS voice energies
  const fIdx = Math.min(motion.human_viseme.length - 1, Math.max(0, frame));
  const viseme = motion.human_viseme[fIdx] || "X";
  const hEnergy = motion.human_energy[fIdx] || 0;
  const cEnergy = motion.claude_energy[fIdx] || 0;

  // Natural eye blink every 3.2s for 4 frames (when not laughing)
  const blinkCycle = frame % 96;
  const isBlinking = blinkCycle >= 91 && blinkCycle <= 94;

  // Human pose selection
  const isShocked = activeLine.idx === 2;
  const isLaughing = activeLine.idx === 5;
  const humanSrc = isLaughing ? ASSETS.humanLaugh : isShocked ? ASSETS.humanShock : ASSETS.humanIdle;

  // Monitor state
  const monitorMode: "code" | "alert" | "success" =
    activeLine.idx === 2 ? "alert" : activeLine.idx === 5 ? "success" : "code";

  // ===== Live 2.5D Puppet Physics =====
  // 1. CLAUDE (NO MOUTH): hops, squashes & stretches driven by real voice energy!
  const claudeHopCycle = Math.abs(Math.sin(t * (activeLine.idx === 3 ? 13 : 10)));
  const claudeHopY =
    cEnergy > 0.08
      ? -(claudeHopCycle * (activeLine.idx === 3 ? 95 : 52) * (0.45 + 0.55 * cEnergy))
      : isLaughing
      ? -Math.abs(Math.sin(t * 7)) * 28
      : Math.sin(t * 2.6) * 3;
  const claudeSquashX =
    cEnergy > 0.08
      ? 1 + (0.5 - claudeHopCycle) * 0.14 * cEnergy
      : 1 + Math.sin(t * 2.6) * 0.015;
  const claudeSquashY =
    cEnergy > 0.08
      ? 1 - (0.5 - claudeHopCycle) * 0.14 * cEnergy
      : 1 - Math.sin(t * 2.6) * 0.015;
  const claudeRot =
    cEnergy > 0.08 ? Math.sin(t * 8.5) * (activeLine.idx === 3 ? 7.5 : 4.5) * cEnergy : 0;
  const claudeShadowScale = Math.max(0.55, 1 + claudeHopY / 180);

  // 2. HUMAN (TÚ): animated talking nods, lean-in, breathing, laugh bounce & shock shiver
  const humanTalkY = isShocked
    ? Math.sin(frame * 1.9) * (6 + hEnergy * 10)
    : isLaughing
    ? -Math.abs(Math.sin(t * 9)) * 18
    : -(hEnergy * 14 * Math.abs(Math.sin(t * 12))) + Math.sin(t * 2.2) * 4;
  const humanRot = isShocked
    ? Math.sin(frame * 1.4) * 3.2
    : isLaughing
    ? Math.sin(t * 6) * 3.5
    : hEnergy > 0.08
    ? -2.5 - Math.sin(t * 9) * 2.5 * hEnergy
    : Math.sin(t * 1.8) * 0.8;
  const humanScaleY = 1 + (hEnergy * 0.035 * Math.sin(t * 12)) + Math.sin(t * 2.2) * 0.008;
  const humanScaleX = 1 - (hEnergy * 0.02 * Math.sin(t * 12));

  // ===== Dynamic Camera Choreography over the Live Puppet Stage =====
  // Wide establish -> Medium close-up on TÚ -> Hero close-up on CLAUDE -> Panic zoom on TÚ -> Hop close-up on CLAUDE -> Wide Finale
  const camSpring = spring({ frame: Math.floor(lt * fps), fps, config: { damping: 16, stiffness: 110 } });
  let camScale = 1.02;
  let camX = 0;
  let camY = 0;

  if (activeLine.idx === 0) {
    if (t < 1.2) {
      camScale = interpolate(t, [0, 1.2], [1.0, 1.05], { extrapolateRight: "clamp" });
    } else {
      // Smooth punch-in toward TÚ talking so his Rhubarb mouth is super visible!
      const p = interpolate(t, [1.2, 2.0], [0, 1], { extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
      camScale = 1.05 + p * 0.34;
      camX = -p * 180;
      camY = -p * 90;
    }
  } else if (activeLine.idx === 1) {
    // Punch-in toward CLAUDE hopping on the desk!
    camScale = 1.38 + lt * 0.015;
    camX = 205;
    camY = -100;
  } else if (activeLine.idx === 2) {
    // Dramatic panic zoom + shake on TÚ!
    const shake = Math.sin(frame * 2.1) * 14 * interpolate(lt, [0, 1.5], [1, 0.35], { extrapolateRight: "clamp" });
    camScale = 1.46 + lt * 0.02;
    camX = -190 + shake;
    camY = -110 + Math.cos(frame * 2.4) * 9;
  } else if (activeLine.idx === 3) {
    // Follow CLAUDE's energetic hop!
    camScale = 1.26 + 0.08 * camSpring;
    camX = 140;
    camY = -70;
  } else if (activeLine.idx === 4) {
    // Deadpan wide two-shot
    camScale = interpolate(lt, [0, 2.2], [1.02, 1.08], { extrapolateRight: "clamp" });
    camX = 0;
    camY = 0;
  } else {
    // Finale wide celebration two-shot
    camScale = interpolate(lt, [0, 5.5], [1.03, 1.09], { extrapolateRight: "clamp" });
    camX = 0;
    camY = 0;
  }

  const activeChunk = CHUNKS.find((c) => t >= c.start && t < c.end);
  const hud = HUD_CONFIG[activeLine.idx];
  const isClaude = activeLine.speaker === "CLAUDE";
  const accent = isClaude ? "#E88D67" : "#38BDF8";

  // Mouth anchor coordinates (calibrated from human_idle_nomouth & human_shock_nomouth)
  const mouthLeftPct = isShocked ? "50.0%" : "43.5%";
  const mouthTopPct = isShocked ? "35.2%" : "34.0%";

  return (
    <AbsoluteFill style={{ backgroundColor: "#0B1020", overflow: "hidden" }}>
      <Audio src={staticFile("duo_nb/master.wav")} />

      {/* ===== LIVE 2.5D ANIMATED PUPPET STAGE ===== */}
      <AbsoluteFill
        style={{
          transform: `translate(${camX}px, ${camY}px) scale(${camScale})`,
          transformOrigin: "50% 55%",
        }}
      >
        {/* 1. Empty Nighttime Developer Studio Background */}
        <Img
          src={ASSETS.bg}
          style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover" }}
        />

        {/* 2. Live Animated Monitor Screen Overlay */}
        <MonitorOverlay mode={monitorMode} t={t} />

        {/* 3. Dynamic Contact Shadow under Claude on the Wooden Desk */}
        <div
          style={{
            position: "absolute",
            left: 115,
            top: 1295,
            width: 310,
            height: 52,
            borderRadius: "50%",
            background: "rgba(0,0,0,0.48)",
            filter: "blur(12px)",
            transform: `scale(${claudeShadowScale})`,
          }}
        />

        {/* 4. Independent Animated CLAUDE Voxel Puppet (STRICTLY NO MOUTH!) */}
        <div
          style={{
            position: "absolute",
            left: 65,
            top: 970,
            width: 390,
            height: 342,
            transform: `translateY(${claudeHopY}px) scale(${claudeSquashX}, ${claudeSquashY}) rotate(${claudeRot}deg)`,
            transformOrigin: "50% 92%",
            filter: "drop-shadow(0 16px 24px rgba(0,0,0,0.45))",
          }}
        >
          <Img src={ASSETS.claude} style={{ width: "100%", height: "100%", objectFit: "contain" }} />
        </div>

        {/* Floating Animated Code Particles around Claude when he speaks */}
        {(cEnergy > 0.08 || isLaughing) && (
          <svg
            width="1080"
            height="1920"
            viewBox="0 0 1080 1920"
            style={{ position: "absolute", pointerEvents: "none" }}
          >
            {[...Array(16)].map((_, i) => {
              const px = 90 + random("cp_x" + i) * 380;
              const py = 1120 - ((t * (120 + random("cp_s" + i) * 140) + i * 40) % 320);
              const op = 0.35 + 0.6 * Math.abs(Math.sin(t * 7 + i));
              const col = isLaughing ? "#FDE047" : i % 2 === 0 ? "#E88D67" : "#38BDF8";
              return <rect key={i} x={px} y={py} width="12" height="12" rx="2" fill={col} opacity={op} />;
            })}
          </svg>
        )}

        {/* 5. Independent Animated CHIBI HUMAN Puppet (TÚ) + Rhubarb Lip Sync + Eye Blinks */}
        <div
          style={{
            position: "absolute",
            left: isShocked || isLaughing ? 545 : 535,
            top: isShocked || isLaughing ? 780 : 770,
            width: isShocked || isLaughing ? 470 : 485,
            height: isShocked || isLaughing ? 850 : 870,
            transform: `translateY(${humanTalkY}px) scale(${humanScaleX}, ${humanScaleY}) rotate(${humanRot}deg)`,
            transformOrigin: "55% 85%",
            filter: isShocked
              ? "drop-shadow(-14px 8px 26px rgba(239,68,68,0.55))"
              : "drop-shadow(0 18px 28px rgba(0,0,0,0.48))",
          }}
        >
          <Img src={humanSrc} style={{ width: "100%", height: "100%", objectFit: "contain" }} />

          {/* Real Rhubarb Lip-Sync Mouth Overlay (on idle & shock puppets) */}
          {!isLaughing && (
            <div
              style={{
                position: "absolute",
                left: mouthLeftPct,
                top: mouthTopPct,
                width: "14%",
                height: "6.5%",
                transform: "translate(-50%, -50%)",
              }}
            >
              <RhubarbMouth viseme={viseme} shocked={isShocked} />
            </div>
          )}

          {/* Natural Eye Blinks on Idle Human */}
          {!isShocked && !isLaughing && isBlinking && (
            <>
              <div
                style={{
                  position: "absolute",
                  left: "36.5%",
                  top: "26.2%",
                  width: "8.5%",
                  height: "5.2%",
                  borderRadius: "50%",
                  background: "#E8C3A4",
                  borderBottom: "4px solid #4A2C1D",
                  transform: "translate(-50%, -50%)",
                }}
              />
              <div
                style={{
                  position: "absolute",
                  left: "52.2%",
                  top: "26.8%",
                  width: "10.5%",
                  height: "5.6%",
                  borderRadius: "50%",
                  background: "#E8C3A4",
                  borderBottom: "4px solid #4A2C1D",
                  transform: "translate(-50%, -50%)",
                }}
              />
            </>
          )}
        </div>
      </AbsoluteFill>

      {/* Subtle top dark gradient for clean captions */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 520,
          background: "linear-gradient(180deg, rgba(6,10,22,0.85) 0%, rgba(6,10,22,0.35) 62%, rgba(6,10,22,0) 100%)",
          pointerEvents: "none",
        }}
      />

      {/* Red panic vignette on shock line */}
      {isShocked && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            boxShadow: `inset 0 0 180px rgba(239, 68, 68, ${0.35 + 0.25 * Math.abs(Math.sin(t * 11))})`,
            pointerEvents: "none",
          }}
        />
      )}

      {/* Animated HUD Notification Pill */}
      {hud && (
        <div
          style={{
            position: "absolute",
            top: 90,
            left: 0,
            right: 0,
            display: "flex",
            justifyContent: "center",
            transform: `translateY(${interpolate(camSpring, [0, 1], [-36, 0])}px)`,
            opacity: camSpring,
          }}
        >
          <div
            style={{
              background: hud.bg,
              border: `3px solid ${hud.border}`,
              borderRadius: 999,
              padding: "12px 30px",
              color: hud.text,
              fontFamily: "'Liberation Sans', 'DejaVu Sans', sans-serif",
              fontSize: 30,
              fontWeight: 900,
              letterSpacing: "0.8px",
              boxShadow: "0 10px 28px rgba(0,0,0,0.45)",
            }}
          >
            {hud.label}
          </div>
        </div>
      )}

      {/* Color-coded Speaker Pill + Spaced Karaoke Subtitles */}
      {activeChunk && (
        <div
          style={{
            position: "absolute",
            top: 190,
            left: 60,
            right: 60,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: 14,
          }}
        >
          <div
            style={{
              background: accent,
              color: "#0B1020",
              fontFamily: "'Liberation Sans', 'DejaVu Sans', sans-serif",
              fontWeight: 900,
              fontSize: 28,
              padding: "5px 22px",
              borderRadius: 999,
              letterSpacing: "1.5px",
              boxShadow: "0 4px 14px rgba(0,0,0,0.4)",
            }}
          >
            {activeChunk.speaker}
          </div>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              justifyContent: "center",
              gap: "8px 24px",
              fontFamily: "'Liberation Sans', 'DejaVu Sans', sans-serif",
              fontWeight: 900,
              fontSize: 62,
              lineHeight: 1.2,
              textAlign: "center",
              textShadow: "0 5px 16px rgba(0,0,0,0.9), 0 0 6px rgba(0,0,0,0.95)",
              transform: `scale(${interpolate(t, [activeChunk.start, activeChunk.start + 0.1], [0.93, 1], {
                extrapolateRight: "clamp",
                easing: Easing.out(Easing.cubic),
              })})`,
            }}
          >
            {activeChunk.words.map((w, i) => {
              const spoken = t >= w.s;
              const current = t >= w.s && t <= w.e + 0.08;
              return (
                <span
                  key={i}
                  style={{
                    color: current ? accent : spoken ? "#FFFFFF" : "rgba(255,255,255,0.48)",
                    display: "inline-block",
                  }}
                >
                  {w.t}
                </span>
              );
            })}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};
