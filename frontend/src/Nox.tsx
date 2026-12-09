/**
 * Nox, el murciélago guardián de NullDial.
 *
 * Los murciélagos "escuchan" con ecolocalización y detectan una amenaza antes
 * de que llegue: justo lo que NullDial hace con cada llamada y SMS. Nox es
 * gruñón con los extraños, se asusta cuando alguien toca la puerta y lleva un
 * escudo con cerradura en el pecho.
 *
 *  - watch: vigilando (cara de pocos amigos)
 *  - happy: satisfecho, todo bajo control
 *  - alert: asustado, alguien está tocando la puerta (handshakes pendientes)
 *  - sleep: colgado de cabeza, dormido (sin conexión con el servidor)
 */

export type NoxMood = "watch" | "happy" | "alert" | "sleep";

// Paleta "Medianoche": negro, rojo y blanco.
const C = {
  body: "#26262F",
  wing: "#17171E",
  bone: "#3E3E4C",
  rim: "#41414F",
  muzzle: "#3A3A46",
  bib: "#33333E",
  red: "#E11D2E",
  blush: "#FF4D5E",
  white: "#FFFFFF",
  ink: "#0B0B10",
  branch: "#6B4F3A",
};

const LABEL: Record<NoxMood, string> = {
  watch: "Nox está vigilando tu línea",
  happy: "Nox está satisfecho: todo bajo control",
  alert: "Nox está asustado: alguien toca la puerta",
  sleep: "Nox está dormido: sin conexión",
};

export default function Nox({ mood = "watch", size = 96, title }: { mood?: NoxMood; size?: number; title?: string }) {
  const label = title ?? LABEL[mood];
  return (
    <svg
      className={`nox nox-${mood}`}
      width={size}
      height={Math.round((size * 130) / 140)}
      viewBox="-10 -8 140 130"
      role="img"
      aria-label={label}
    >
      <title>{label}</title>
      {mood === "sleep" ? <Sleeping /> : <Awake mood={mood} />}
    </svg>
  );
}

function Wing({ up }: { up: boolean }) {
  const d = up
    ? "M36 56 L-4 10 Q4 32 -2 44 Q8 42 8 54 Q16 48 20 62 Q28 58 34 74 Z"
    : "M36 58 L4 34 Q6 50 4 60 Q12 56 14 66 Q20 61 24 72 Q30 68 34 80 Z";
  const bones = up ? "M35 58 L-2 14 M35 60 L2 40 M35 64 L14 52" : "M35 60 L6 36 M35 62 L8 58 M35 66 L18 64";
  return (
    <>
      <path d={d} fill={C.wing} stroke={C.rim} strokeWidth="1.4" strokeLinejoin="round" />
      <path d={bones} stroke={C.bone} strokeWidth="2" strokeLinecap="round" fill="none" />
    </>
  );
}

function Eyes({ mood }: { mood: Exclude<NoxMood, "sleep"> }) {
  const cy = 50;
  const [L, R] = [41, 79];

  if (mood === "happy") {
    return (
      <g fill="none" strokeLinecap="round">
        {[L, R].map((c) => (
          <path key={c} d={`M${c - 8} ${cy + 3} Q${c} ${cy - 6} ${c + 8} ${cy + 3}`} stroke={C.white} strokeWidth="4" />
        ))}
        <path d={`M${L - 10} ${cy - 12} L${L + 9} ${cy - 7} M${R + 10} ${cy - 12} L${R - 9} ${cy - 7}`} stroke={C.red} strokeWidth="4" />
      </g>
    );
  }

  if (mood === "alert") {
    return (
      <g>
        {[L, R].map((c) => (
          <g key={c}>
            <circle cx={c} cy={cy} r="14" fill={C.white} />
            <circle cx={c} cy={cy + 1} r="3" fill={C.ink} />
          </g>
        ))}
        <path
          d={`M${L - 11} ${cy - 19} Q${L} ${cy - 25} ${L + 9} ${cy - 17} M${R + 11} ${cy - 19} Q${R} ${cy - 25} ${R - 9} ${cy - 17}`}
          fill="none"
          stroke={C.white}
          strokeWidth="3"
          strokeLinecap="round"
        />
      </g>
    );
  }

  // watch: mirada de pocos amigos (párpado en diagonal + ceja roja)
  return (
    <g className="nox-eyes">
      {([
        [L, 1],
        [R, -1],
      ] as const).map(([c, sg]) => {
        const px = c + 2.5 * sg;
        const lid =
          sg === 1
            ? `M${c - 15} ${cy - 15} L${c + 15} ${cy - 15} L${c + 15} ${cy + 1} L${c - 15} ${cy - 8} Z`
            : `M${c - 15} ${cy - 15} L${c + 15} ${cy - 15} L${c + 15} ${cy - 8} L${c - 15} ${cy + 1} Z`;
        const brow = sg === 1 ? `M${c - 13} ${cy - 7} L${c + 13} ${cy + 1}` : `M${c - 13} ${cy + 1} L${c + 13} ${cy - 7}`;
        return (
          <g key={c}>
            <circle cx={c} cy={cy} r="12" fill={C.white} />
            <circle cx={px} cy={cy + 3.5} r="5.2" fill={C.ink} />
            <circle cx={px + 1.8} cy={cy + 1.2} r="1.8" fill={C.white} />
            <path d={lid} fill={C.body} />
            <path d={brow} stroke={C.red} strokeWidth="4" strokeLinecap="round" />
          </g>
        );
      })}
    </g>
  );
}

function Awake({ mood }: { mood: Exclude<NoxMood, "sleep"> }) {
  const up = mood === "alert";
  const happy = mood === "happy";
  return (
    <>
      <g className="nox-all">
        {/* alas de membrana (la derecha es la izquierda en espejo) */}
        <g className="nox-wing-l">
          <Wing up={up} />
        </g>
        <g className="nox-wing-r">
          <g transform="translate(120 0) scale(-1 1)">
            <Wing up={up} />
          </g>
        </g>

        {/* orejotas */}
        <path d="M34 36 Q22 14 18 -2 Q36 8 50 24 Z" fill={C.body} stroke={C.rim} strokeWidth="1.5" strokeLinejoin="round" />
        <path d="M34 30 Q26 16 24 6 Q36 14 44 24 Z" fill={C.red} />
        <path d="M86 36 Q98 14 102 -2 Q84 8 70 24 Z" fill={C.body} stroke={C.rim} strokeWidth="1.5" strokeLinejoin="round" />
        <path d="M86 30 Q94 16 96 6 Q84 14 76 24 Z" fill={C.red} />

        {/* cuerpo, mechón y brillo */}
        <path d="M60 18 C86 18 98 38 98 62 C98 90 82 106 60 106 C38 106 22 90 22 62 C22 38 34 18 60 18 Z" fill={C.body} stroke={C.rim} strokeWidth="1.5" />
        <path d="M50 21 Q53 10 57 18 Q60 6 63 18 Q67 10 70 21 Z" fill={C.body} stroke={C.rim} strokeWidth="1.3" strokeLinejoin="round" />
        <ellipse cx="42" cy="30" rx="9" ry="4.5" transform="rotate(-30 42 30)" fill="#FFFFFF" opacity=".08" />

        {/* pelo del pecho */}
        <path d="M38 78 L44 74 L48 79 L54 74 L60 79 L66 74 L72 79 L76 74 L82 78 Q82 100 60 104 Q38 100 38 78 Z" fill={C.bib} />

        <Eyes mood={mood} />

        {/* hocico, nariz y boca con colmillos */}
        <ellipse cx="60" cy="66" rx="13" ry="9" fill={C.muzzle} />
        <path d="M54.5 61 Q60 57.5 65.5 61 Q64 66 60 66.5 Q56 66 54.5 61 Z" fill={C.ink} />
        <circle cx="57.6" cy="62.3" r="1" fill={C.muzzle} />
        <circle cx="62.4" cy="62.3" r="1" fill={C.muzzle} />
        {up ? (
          <>
            <ellipse cx="60" cy="71" rx="4" ry="3.4" fill={C.ink} />
            <path d="M56.6 68.6 l1.4 2.8 l1.4 -2.8 Z M60.6 68.6 l1.4 2.8 l1.4 -2.8 Z" fill={C.white} />
          </>
        ) : (
          <>
            <path
              d={happy ? "M53 68 Q60 72 67 68" : "M53 69 Q60 68.5 67 69"}
              fill="none"
              stroke={C.ink}
              strokeWidth="1.8"
              strokeLinecap="round"
            />
            <path d="M55 69 l1.6 3.6 l1.6 -3.2 Z M61.8 69.4 l1.6 3.2 l1.6 -3.6 Z" fill={C.white} />
          </>
        )}
        <ellipse cx="30" cy="66" rx="4.5" ry="2.8" fill={C.blush} opacity=".5" />
        <ellipse cx="90" cy="66" rx="4.5" ry="2.8" fill={C.blush} opacity=".5" />

        {/* escudo con cerradura: su firma de seguridad */}
        <path d="M60 78 C65 80.5 70 81 74 80 L74 88 C74 97 67 102 60 105 C53 102 46 97 46 88 L46 80 C50 81 55 80.5 60 78 Z" fill={C.white} />
        <g className="nox-keyhole" fill={C.red}>
          <circle cx="60" cy="88" r="3.6" />
          <path d="M58.1 90 L61.9 90 L62.8 98 L57.2 98 Z" />
        </g>

        {/* patitas con garras */}
        <path d="M50 105 l-2 5 M52 106 l0 5 M54 105 l2 5 M66 105 l-2 5 M68 106 l0 5 M70 105 l2 5" stroke={C.red} strokeWidth="2.2" strokeLinecap="round" />
      </g>

      {up && (
        <g className="nox-scared">
          <path d="M106 24 Q110 32 106 36 Q102 32 106 24 Z" fill="#8FD3FF" />
          <path d="M-4 70 l7 0 M124 70 l-7 0 M0 82 l6 -2" stroke={C.white} strokeWidth="2.5" strokeLinecap="round" opacity=".7" />
        </g>
      )}
    </>
  );
}

function Sleeping() {
  return (
    <>
      <path d="M6 6 Q60 0 114 8" stroke={C.branch} strokeWidth="5" strokeLinecap="round" fill="none" />
      <g className="nox-hang">
        <path d="M54 6 l0 18 M66 6 l0 18 M52 8 q2 -5 4 0 M64 8 q2 -5 4 0" stroke={C.red} strokeWidth="2.6" strokeLinecap="round" fill="none" />
        {/* envuelto en sus alas */}
        <path d="M30 60 C30 34 44 22 60 22 C76 22 90 34 90 60 C90 86 76 100 60 100 C44 100 30 86 30 60 Z" fill={C.wing} stroke={C.rim} strokeWidth="1.4" />
        <path d="M60 24 L60 98 M40 34 Q48 60 44 92 M80 34 Q72 60 76 92" stroke={C.bone} strokeWidth="2" fill="none" strokeLinecap="round" />
        {/* cabeza abajo, asomando */}
        <ellipse cx="60" cy="84" rx="20" ry="16" fill={C.body} stroke={C.rim} strokeWidth="1.4" />
        <path d="M46 92 Q38 104 34 116 Q48 108 54 98 Z" fill={C.body} stroke={C.rim} strokeWidth="1.4" strokeLinejoin="round" />
        <path d="M45 96 Q40 104 38 110 Q46 105 50 99 Z" fill={C.red} />
        <path d="M74 92 Q82 104 86 116 Q72 108 66 98 Z" fill={C.body} stroke={C.rim} strokeWidth="1.4" strokeLinejoin="round" />
        <path d="M75 96 Q80 104 82 110 Q74 105 70 99 Z" fill={C.red} />
        <path d="M47 86 Q52 82 57 86 M63 86 Q68 82 73 86" fill="none" stroke={C.white} strokeWidth="2.6" strokeLinecap="round" />
        <path d="M57 77 Q60 79.5 63 77 Q62 74 60 74 Q58 74 57 77 Z" fill={C.ink} />
        <path d="M55 79 l1.4 -3 l1.4 3 Z M61.2 79 l1.4 -3 l1.4 3 Z" fill={C.white} />
      </g>
      <g className="nox-z" fill={C.white} fontFamily="system-ui, sans-serif" fontWeight={800}>
        <text x="94" y="96" fontSize="13">z</text>
        <text x="102" y="86" fontSize="9">z</text>
      </g>
    </>
  );
}
