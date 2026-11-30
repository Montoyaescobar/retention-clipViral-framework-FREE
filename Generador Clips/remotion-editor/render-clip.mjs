import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { bundle } from "@remotion/bundler";
import { renderMedia, selectComposition } from "@remotion/renderer";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--props" && argv[i + 1]) args.props = argv[++i];
    else if (argv[i] === "--out" && argv[i + 1]) args.out = argv[++i];
    else if (argv[i] === "--concurrency" && argv[i + 1]) args.concurrency = Number(argv[++i]);
    else if (argv[i] === "--frames" && argv[i + 1]) args.frames = argv[++i];
    else if (argv[i] === "--log" && argv[i + 1]) args.log = argv[++i];
    else if (argv[i] === "--browser-executable" && argv[i + 1]) args.browserExecutable = argv[++i];
  }
  return args;
}

function detectBrowserExecutable(explicitPath) {
  if (explicitPath && fs.existsSync(explicitPath)) return explicitPath;
  const candidates = [
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
    "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
  ];
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  return null;
}

function parseFrameRange(framesArg) {
  if (!framesArg) return null;
  const parts = String(framesArg).split("-").map((n) => parseInt(n.trim(), 10));
  if (parts.length === 2 && !Number.isNaN(parts[0]) && !Number.isNaN(parts[1])) {
    return [Math.max(0, parts[0]), Math.max(parts[0], parts[1])];
  }
  return null;
}

const MIME_TYPES = {
  ".mp4": "video/mp4",
  ".mov": "video/quicktime",
  ".webm": "video/webm",
  ".mp3": "audio/mpeg",
  ".wav": "audio/wav",
  ".m4a": "audio/mp4",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".ttf": "font/ttf",
  ".otf": "font/otf",
  ".woff2": "font/woff2",
};

function startAssetServer(fileMap) {
  return new Promise((resolve, reject) => {
    const server = http.createServer((req, res) => {
      const urlPath = (req.url || "").split("?")[0];
      const match = /^\/asset\/([^/]+)$/.exec(urlPath);
      if (!match || !fileMap.has(match[1])) {
        res.writeHead(404);
        res.end("Not found");
        return;
      }

      const filePath = fileMap.get(match[1]);
      if (!fs.existsSync(filePath)) {
        res.writeHead(404);
        res.end("File missing");
        return;
      }

      const stat = fs.statSync(filePath);
      const ext = path.extname(filePath).toLowerCase();
      const contentType = MIME_TYPES[ext] || "application/octet-stream";
      const range = req.headers.range;

      res.setHeader("Access-Control-Allow-Origin", "*");
      res.setHeader("Accept-Ranges", "bytes");

      if (range) {
        const parts = range.replace(/bytes=/, "").split("-");
        const start = parseInt(parts[0], 10);
        const end = parts[1] ? parseInt(parts[1], 10) : stat.size - 1;
        const chunkSize = end - start + 1;
        res.writeHead(206, {
          "Content-Range": `bytes ${start}-${end}/${stat.size}`,
          "Content-Length": chunkSize,
          "Content-Type": contentType,
        });
        fs.createReadStream(filePath, { start, end }).pipe(res);
      } else {
        res.writeHead(200, {
          "Content-Length": stat.size,
          "Content-Type": contentType,
        });
        fs.createReadStream(filePath).pipe(res);
      }
    });

    server.on("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address();
      resolve({ server, port: addr.port });
    });
  });
}

function registerLocalAssets(props, port) {
  const fileMap = new Map();
  let counter = 0;

  const toUrl = (localPath) => {
    if (!localPath || typeof localPath !== "string") return localPath;
    if (/^https?:\/\//i.test(localPath)) return localPath;
    const resolved = path.resolve(localPath);
    if (!fs.existsSync(resolved)) return null;
    const ext = path.extname(resolved).toLowerCase();
    const id = `f${++counter}${ext}`;
    fileMap.set(id, resolved);
    return `http://127.0.0.1:${port}/asset/${id}`;
  };

  const cloned = structuredClone(props);
  cloned.videoUrl = toUrl(cloned.videoUrl) || "";
  cloned.fontUrl = toUrl(cloned.fontUrl) || "";
  if (cloned.montserratFontUrl) cloned.montserratFontUrl = toUrl(cloned.montserratFontUrl);
  if (cloned.emojiFontUrl) cloned.emojiFontUrl = toUrl(cloned.emojiFontUrl);
  if (cloned.brandWatermark?.imageUrl) cloned.brandWatermark.imageUrl = toUrl(cloned.brandWatermark.imageUrl);
  if (cloned.bottomLogo?.imageUrl) cloned.bottomLogo.imageUrl = toUrl(cloned.bottomLogo.imageUrl);
  if (cloned.hookReaction?.imageUrl) cloned.hookReaction.imageUrl = toUrl(cloned.hookReaction.imageUrl);
  if (cloned.epicMusic?.audioUrl) cloned.epicMusic.audioUrl = toUrl(cloned.epicMusic.audioUrl);
  if (cloned.bgm?.audioUrl) cloned.bgm.audioUrl = toUrl(cloned.bgm.audioUrl);
  if (cloned.voiceover?.audioUrl) cloned.voiceover.audioUrl = toUrl(cloned.voiceover.audioUrl);

  if (Array.isArray(cloned.scenes)) {
    for (const sc of cloned.scenes) {
      const rawSceneVideo = sc?.videoUrl || sc?.video_file;
      if (rawSceneVideo) {
        sc.videoUrl = toUrl(rawSceneVideo) || "";
      }
    }
  }

  if (Array.isArray(cloned.callouts)) {
    for (const co of cloned.callouts) {
      if (co.reaction?.imageUrl) {
        co.reaction.imageUrl = toUrl(co.reaction.imageUrl);
      }
    }
  }

  if (Array.isArray(cloned.sfx)) {
    const validSfx = [];
    for (const item of cloned.sfx) {
      const rawSrc = item?.audioUrl || item?.path;
      if (!rawSrc) continue;
      const mappedUrl = toUrl(rawSrc);
      if (!mappedUrl) {
        console.warn(`[Remotion][WARN] SFX no encontrado en disco, se omite: ${rawSrc}`);
        continue;
      }
      validSfx.push({
        ...item,
        audioUrl: mappedUrl,
      });
    }
    cloned.sfx = validSfx;
  }

  return { fileMap, mappedProps: cloned };
}

async function main() {
  const args = parseArgs(process.argv);
  if (!args.props || !args.out) {
    console.error("Uso: node render-clip.mjs --props <props.json> --out <salida.mp4> [--frames 0-90] [--log verbose]");
    process.exit(1);
  }

  const browserExecutable = detectBrowserExecutable(args.browserExecutable);
  const frameRange = parseFrameRange(args.frames);
  const logLevel = args.log || "info";

  console.log(`[Remotion] Navegador: ${browserExecutable || "descarga automática"}`);
  if (frameRange) console.log(`[Remotion] Rango de prueba: frames ${frameRange[0]}-${frameRange[1]}`);

  const rawProps = JSON.parse(fs.readFileSync(path.resolve(args.props), "utf-8"));
  const tempFileMap = new Map();
  const { server, port } = await startAssetServer(tempFileMap);
  console.log(`[Remotion] Servidor local de assets en http://127.0.0.1:${port}`);

  try {
    const { fileMap, mappedProps } = registerLocalAssets(rawProps, port);
    for (const [k, v] of fileMap.entries()) {
      tempFileMap.set(k, v);
    }

    const entryPoint = path.join(__dirname, "src", "index.ts");
    console.log("[Remotion] Empaquetando composición (bundle)...");
    const bundleLocation = await bundle({
      entryPoint,
      onProgress: (p) => {
        if (p % 25 === 0 || p === 100) console.log(`  [Remotion] Bundle: ${p}%`);
      },
    });

    console.log("[Remotion] Seleccionando composición...");
    const composition = await selectComposition({
      serveUrl: bundleLocation,
      id: "ClipComposition",
      inputProps: mappedProps,
      browserExecutable,
      logLevel,
    });

    const outPath = path.resolve(args.out);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });

    console.log(`[Remotion] Iniciando renderMedia (${composition.durationInFrames} frames @ ${composition.fps}fps)...`);
    let lastLogged = -10;
    await renderMedia({
      composition,
      serveUrl: bundleLocation,
      codec: "h264",
      pixelFormat: "yuv420p",
      crf: 20,
      audioCodec: "aac",
      audioBitrate: "192k",
      outputLocation: outPath,
      inputProps: mappedProps,
      browserExecutable,
      frameRange: frameRange || undefined,
      concurrency: args.concurrency || 2,
      logLevel,
      onProgress: ({ progress, renderedFrames, encodedFrames }) => {
        const pct = Math.floor(progress * 100);
        if (pct >= lastLogged + 10 || pct === 100) {
          lastLogged = pct;
          console.log(`  [Remotion] Progreso: ${pct}% (render=${renderedFrames}, encode=${encodedFrames})`);
        }
      },
    });
    console.log(`[Remotion] Render finalizado: ${outPath}`);
  } finally {
    server.close();
  }
}

main().catch((err) => {
  console.error("Error en Remotion render-clip.mjs:", err);
  process.exit(1);
});
