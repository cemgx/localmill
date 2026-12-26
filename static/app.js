const TOKEN = window.__LV_TOKEN__;
const APP_NAME = window.__LV_APP_NAME__ || "Localmill";
let OUTPUT_DIR = localStorage.getItem("lv_output_dir") || window.__LV_OUTPUT_DIR__;
const DEFAULT_LANG = (navigator.language || "").toLowerCase().startsWith("tr") ? "tr" : "en";
let LANG = localStorage.getItem("lv_lang") || DEFAULT_LANG;
let ACTIVE_CAT = "all";
let SEARCH_Q = "";
let CURRENT_TOOL = null;
let SELECTED_FILES = [];
let RUN_SEQ = 0;
let FFMPEG_OK = true;
let NATIVE_DIALOGS = true;
let PICKING_DIALOG = false;
let FAVORITES = new Set(JSON.parse(localStorage.getItem("lv_favorites") || "[]"));
const CARD_NODES = new Map();

// Crisp Inline SVG Icons (100% offline)
const ICONS = {
  merge: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 6l4-4 4 4"/><path d="M12 2v10.3a4 4 0 0 1-1.17 2.83L4 22"/><path d="M20 22l-5-5"/></svg>`,
  split: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 3h5v5"/><path d="M8 3H3v5"/><path d="M12 22v-8.3a4 4 0 0 0-1.17-2.83L3 3"/><path d="M21 3l-7.5 7.5"/></svg>`,
  layers: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>`,
  compress: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14h6v6"/><path d="M20 10h-6V4"/><path d="M14 10l7-7"/><path d="M3 21l7-7"/></svg>`,
  lock: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>`,
  rotate: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/></svg>`,
  image: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/></svg>`,
  crop: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6.13 1L6 16a2 2 0 0 0 2 2h15"/><path d="M1 6.13L16 6a2 2 0 0 1 2 2v15"/></svg>`,
  text: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M16 13H8"/><path d="M16 17H8"/></svg>`,
  stamp: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 22h14"/><path d="M19.27 13.73A2.5 2.5 0 0 0 17.5 13h-11A2.5 2.5 0 0 0 4 15.5V17a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-1.5c0-.66-.26-1.3-.73-1.77z"/><path d="M14 13V8.5C14 7 15 7 15 5a3 3 0 0 0-6 0c0 2 1 2 1 3.5V13"/></svg>`,
  scissors: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4L8.12 15.88"/><path d="M14.47 14.48L20 20"/><path d="M8.12 8.12L12 12"/></svg>`,
  video: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="M10 9l5 3-5 3V9z"/></svg>`,
  gauge: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>`,
  audio: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>`,
  wave: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12h2"/><path d="M6 8v8"/><path d="M10 4v16"/><path d="M14 7v10"/><path d="M18 9v6"/><path d="M22 12h-2"/></svg>`,
  sliders: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/></svg>`,
  shield: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/></svg>`,
  qr: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><path d="M14 14h3v3h-3zM20 14v3h-3M14 20h7"/></svg>`,
  key: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="15.5" r="5.5"/><path d="M21 2l-9.6 9.6"/><path d="M15.5 7.5l3 3L22 7l-3-3"/></svg>`,
  hash: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="9" x2="20" y2="9"/><line x1="4" y1="15" x2="20" y2="15"/><line x1="10" y1="3" x2="8" y2="21"/><line x1="16" y1="3" x2="14" y2="21"/></svg>`,
  archive: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="21 8 21 21 3 21 3 8"/><rect x="1" y="3" width="22" height="5"/><line x1="10" y1="12" x2="14" y2="12"/></svg>`,
  code: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>`,
  swap: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 3l4 4-4 4"/><path d="M20 7H4"/><path d="M8 21l-4-4 4-4"/><path d="M4 17h16"/></svg>`,
  upload: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="20" height="20"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>`,
  sun: `<circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/>`,
  moon: `<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>`,
};

// Bilingual UI strings (TR & EN)
const UI = {
  tr: {
    windowTitle: APP_NAME,
    brandHomeTitle: "Ana sayfa",
    searchPlaceholder: "Araç ara... (örn: pdf birleştir, mp4 kırp, exif, zip)",
    outputDir: "Çıktı Klasörü",
    outputDirTitle: "Çıktı Klasörünü Seç / Değiştir",
    themeTitle: "Tema Değiştir",
    langTitle: "Dili İngilizce'ye çevir (EN)",
    cats: {
      all: "Tümü",
      favorites: "Favoriler",
      pdf: "PDF",
      video: "Video",
      audio: "Ses & MP3",
      image: "Görsel",
      privacy: "Gizlilik & Araçlar",
    },
    badges: { pdf: "PDF", video: "Video", audio: "Ses", image: "Görsel", privacy: "Gizlilik" },
    emptyTitle: "Sonuç bulunamadı",
    emptyDesc: "Farklı bir anahtar kelime deneyin veya tüm kategorilere dönün.",
    emptyFavTitle: "Henüz favori araç yok",
    emptyFavDesc: "Sık kullandığınız araçların sağ üstündeki ★ yıldızına tıklayarak buraya sabitleyebilirsiniz.",
    close: "Kapat",
    run: "İşlemi Başlat",
    running: "İşleniyor...",
    genPwd: "Yeni Parola Üret",
    outputHintPrefix: "Çıktı:",
    outputHintTitle: "Çıktı klasörünü değiştirmek için tıkla",
    outputUpdated: "Çıktı klasörü güncellendi.",
    dropMulti: "Dosyaları buraya sürükleyin veya seçmek için tıklayın",
    dropSingle: "Dosyayı buraya sürükleyin veya seçmek için tıklayın",
    dropSub: "Tamamen cihazınızda işlenir • Hiçbir dosya internete yüklenmez",
    preparingFile: "Dosya yerel çalışma alanına hazırlanıyor...",
    uploadFailed: "Yükleme başarısız.",
    selectedFiles: (n, sz) => `${n} dosya seçildi (${sz})`,
    clearAll: "Tümünü Temizle",
    moveUp: "Yukarı taşı",
    moveDown: "Aşağı taşı",
    remove: "Kaldır",
    pagesUnit: (n) => `${n} sayfa`,
    encryptedBadge: "Şifreli",
    trimHint: "Oynatıcıyı istediğiniz saniyeye getirip butonlara basın:",
    setStart: "⏮ Başlangıç Yap",
    setEnd: "Bitiş Yap ⏭",
    sizeReduced: (pct) => ` (%${pct} küçüldü)`,
    showInFolder: "📁 Klasörde Göster",
    openFile: "↗ Dosyayı Aç",
    copy: "Kopyala",
    copied: "Panoya kopyalandı.",
    copyText: "Metni Kopyala",
    entropy: "Entropi:",
    hashMatchOk: "✓ Girdiğiniz Hash ile %100 EŞLEŞİYOR!",
    hashMatchFail: "✕ Girdiğiniz Hash ile EŞLEŞMİYOR!",
    exifCleared: (file, count) => `• ${file}: ${count} gizli etiket temizlendi`,
    moreFiles: (n) => `+ ${n} dosya daha`,
    favAdded: "Favorilere eklendi.",
    favRemoved: "Favorilerden çıkarıldı.",
    allFilesFilter: "Tüm Dosyalar (*.*)",
    genericError: "Bir hata oluştu.",
    doneToast: "İşlem tamamlandı!",
    ffmpegMissing: "FFmpeg bulunamadı — Video ve Ses araçları için FFmpeg kurulu olmalıdır. PDF, Görsel ve Gizlilik araçları sorunsuz çalışır.",
    qrWifi: "Wi-Fi Şablonu",
    qrUrl: "Web Bağlantısı",
    qrIban: "IBAN",
    studio: {
      inputLabel: "Girdi (Metin / JSON / Base64 / Zaman Damgası)",
      inputPlaceholder: "Buraya metin, JSON, Base64 veya Unix zaman damgası yapıştırın...",
      outputLabel: "Sonuç",
      outputPlaceholder: "Sonuç burada görünür...",
      stats: (c, w, l) => `${c} karakter • ${w} kelime • ${l} satır`,
      jsonPretty: "JSON Güzelleştir",
      jsonMin: "JSON Küçült",
      b64Enc: "Base64 Kodla",
      b64Dec: "Base64 Çöz",
      urlEnc: "URL Kodla",
      urlDec: "URL Çöz",
      upper: "BÜYÜK HARF",
      lower: "küçük harf",
      sortDedupe: "Sırala & Tekilleri Al",
      uuid: "UUID Üret",
      timestamp: "Unix ↔ Tarih",
      swap: "⇄ Girdiye Aktar",
      clear: "Temizle",
      copyOut: "Sonucu Kopyala",
      errPrefix: "Dönüştürme hatası: ",
    },
  },
  en: {
    windowTitle: APP_NAME,
    brandHomeTitle: "Home",
    searchPlaceholder: "Search tools... (e.g. merge pdf, trim mp4, exif, zip)",
    outputDir: "Output Folder",
    outputDirTitle: "Select / Change Output Folder",
    themeTitle: "Toggle Theme",
    langTitle: "Switch language to Turkish (TR)",
    cats: {
      all: "All",
      favorites: "Favorites",
      pdf: "PDF",
      video: "Video",
      audio: "Audio & MP3",
      image: "Images",
      privacy: "Privacy & Utils",
    },
    badges: { pdf: "PDF", video: "Video", audio: "Audio", image: "Image", privacy: "Privacy" },
    emptyTitle: "No tools found",
    emptyDesc: "Try a different keyword or switch back to all categories.",
    emptyFavTitle: "No favorite tools yet",
    emptyFavDesc: "Click the ★ star on any tool card to pin your go-to utilities here.",
    close: "Close",
    run: "Run Tool",
    running: "Processing...",
    genPwd: "Generate Password",
    outputHintPrefix: "Output:",
    outputHintTitle: "Click to change output folder",
    outputUpdated: "Output folder updated.",
    dropMulti: "Drop files here or click to browse",
    dropSingle: "Drop a file here or click to browse",
    dropSub: "Processed 100% locally • Nothing ever leaves your device",
    preparingFile: "Preparing file in local workspace...",
    uploadFailed: "Upload failed.",
    selectedFiles: (n, sz) => `${n} file${n === 1 ? "" : "s"} selected (${sz})`,
    clearAll: "Clear All",
    moveUp: "Move up",
    moveDown: "Move down",
    remove: "Remove",
    pagesUnit: (n) => `${n} pg`,
    encryptedBadge: "Locked",
    trimHint: "Seek the player to your desired timestamp and mark:",
    setStart: "⏮ Set Start",
    setEnd: "Set End ⏭",
    sizeReduced: (pct) => ` (${pct}% smaller)`,
    showInFolder: "📁 Show in Folder",
    openFile: "↗ Open File",
    copy: "Copy",
    copied: "Copied to clipboard.",
    copyText: "Copy Text",
    entropy: "Entropy:",
    hashMatchOk: "✓ 100% MATCH with your expected hash!",
    hashMatchFail: "✕ DOES NOT MATCH your expected hash!",
    exifCleared: (file, count) => `• ${file}: ${count} metadata tag(s) removed`,
    moreFiles: (n) => `+ ${n} more file(s)`,
    favAdded: "Pinned to Favorites.",
    favRemoved: "Removed from Favorites.",
    allFilesFilter: "All Files (*.*)",
    genericError: "Something went wrong.",
    doneToast: "Done!",
    ffmpegMissing: "FFmpeg not detected — Video and Audio tools require FFmpeg. PDF, Image, and Privacy tools work without it.",
    qrWifi: "Wi-Fi Preset",
    qrUrl: "Website URL",
    qrIban: "IBAN",
    studio: {
      inputLabel: "Input (Text / JSON / Base64 / Timestamp)",
      inputPlaceholder: "Paste text, JSON, Base64, or a Unix timestamp here...",
      outputLabel: "Output",
      outputPlaceholder: "Result appears here...",
      stats: (c, w, l) => `${c} chars • ${w} words • ${l} lines`,
      jsonPretty: "Format JSON",
      jsonMin: "Minify JSON",
      b64Enc: "Base64 Encode",
      b64Dec: "Base64 Decode",
      urlEnc: "URL Encode",
      urlDec: "URL Decode",
      upper: "UPPERCASE",
      lower: "lowercase",
      sortDedupe: "Sort & Dedupe",
      uuid: "Generate UUID",
      timestamp: "Unix ↔ Date",
      swap: "⇄ Move to Input",
      clear: "Clear",
      copyOut: "Copy Output",
      errPrefix: "Transform error: ",
    },
  },
};

const L = (v) => (v && typeof v === "object" && ("tr" in v || "en" in v) ? (v[LANG] ?? v.tr ?? v.en) : v);
const T = () => UI[LANG] || UI.tr;

// All 34 Tools (Bilingual TR + EN)
const TOOLS = [
  // ============ PDF (10) ============
  {
    id: "pdf_merge", cat: "pdf", icon: "merge",
    title: { tr: "PDF Birleştir", en: "Merge PDF" },
    desc: { tr: "Birden fazla PDF dosyasını istediğiniz sırada tek belgede birleştirin.", en: "Combine multiple PDF documents in any order into a single file." },
    keywords: "pdf birlestir merge combine join ekle uc uca",
    multiple: true, reorder: true, filter: "PDF (*.pdf)", accept: ".pdf",
    fields: [{ name: "output_name", label: { tr: "Çıktı Dosya Adı (Opsiyonel)", en: "Output File Name (Optional)" }, type: "text", placeholder: { tr: "birlesmis_pdf", en: "merged_pdf" } }],
  },
  {
    id: "pdf_split", cat: "pdf", icon: "split",
    title: { tr: "PDF Böl & Sayfa Çıkar", en: "Split & Extract PDF" },
    desc: { tr: "Belirli sayfaları (örn. 1-3, 5) ayırın veya her sayfayı ayrı PDF yapın.", en: "Extract specific page ranges (e.g. 1-3, 5) or split every page into separate PDFs." },
    keywords: "pdf bol ayir sayfa cikar split extract pages",
    multiple: false, filter: "PDF (*.pdf)", accept: ".pdf",
    fields: [
      { name: "mode", label: { tr: "Bölme Modu", en: "Split Mode" }, type: "select", value: "range", options: [
        ["range", { tr: "Belirli sayfa aralığını çıkar", en: "Extract specific page range" }],
        ["all", { tr: "Her sayfayı ayrı PDF yap", en: "Split every page into its own PDF" }],
      ] },
      { name: "pages", label: { tr: "Sayfa Aralığı", en: "Page Range" }, type: "text", placeholder: { tr: "Örn: 1-3, 5, 8-", en: "e.g. 1-3, 5, 8-" }, enableWhen: { field: "mode", eq: "range" } },
    ],
  },
  {
    id: "pdf_organize", cat: "pdf", icon: "layers",
    title: { tr: "PDF Sayfa Sil & Sırala", en: "Organize & Delete Pages" },
    desc: { tr: "İstenmeyen PDF sayfalarını silin, sırayı değiştirin veya belgeyi ters çevirin.", en: "Remove unwanted pages, reorder page sequence, or reverse a PDF." },
    keywords: "pdf sayfa sil kaldir sirala ters cevir delete remove reorder reverse organize",
    multiple: false, filter: "PDF (*.pdf)", accept: ".pdf",
    fields: [
      { name: "action", label: { tr: "İşlem", en: "Action" }, type: "select", value: "delete", options: [
        ["delete", { tr: "Belirtilen Sayfaları Sil", en: "Delete Specified Pages" }],
        ["reorder", { tr: "Özel Sırayla Yeniden Diz", en: "Reorder with Custom Sequence" }],
        ["reverse", { tr: "Tüm Sayfa Sırasını Ters Çevir", en: "Reverse All Pages" }],
      ] },
      { name: "pages", label: { tr: "Sayfa Numaraları", en: "Page Numbers" }, type: "text", placeholder: { tr: "Örn: 2, 4-5", en: "e.g. 2, 4-5" }, enableWhen: { field: "action", neq: "reverse" } },
    ],
  },
  {
    id: "pdf_compress", cat: "pdf", icon: "compress",
    title: { tr: "PDF Sıkıştır", en: "Compress PDF" },
    desc: { tr: "Büyük PDF dosyalarını kaliteyi koruyarak yerel olarak küçültün.", en: "Shrink large PDF files locally while keeping text sharp and readable." },
    keywords: "pdf sikistir kucult boyut compress optimize shrink size",
    multiple: true, filter: "PDF (*.pdf)", accept: ".pdf",
    fields: [
      { name: "level", label: { tr: "Sıkıştırma Seviyesi", en: "Compression Level" }, type: "select", value: "medium", options: [
        ["low", { tr: "Düşük (Sadece yapısal temizlik)", en: "Low (Lossless structural cleanup)" }],
        ["medium", { tr: "Orta (Dengeli kalite/boyut)", en: "Medium (Balanced quality & size)" }],
        ["high", { tr: "Yüksek (Maksimum küçültme)", en: "High (Maximum size reduction)" }],
      ] },
    ],
  },
  {
    id: "pdf_security", cat: "pdf", icon: "lock",
    title: { tr: "PDF Şifrele / Şifre Kaldır", en: "Protect / Unlock PDF" },
    desc: { tr: "PDF'lerinizi AES-256 ile kilitleyin veya parolasını bildiğiniz PDF'i açın.", en: "Lock PDFs with AES-256 encryption or remove password protection." },
    keywords: "pdf sifrele kilit parola kaldir unlock protect encrypt decrypt password",
    multiple: false, filter: "PDF (*.pdf)", accept: ".pdf",
    fields: [
      { name: "action", label: { tr: "İşlem", en: "Action" }, type: "select", value: "encrypt", options: [
        ["encrypt", { tr: "PDF'i Şifrele (AES-256)", en: "Encrypt PDF (AES-256)" }],
        ["decrypt", { tr: "PDF Şifresini Kaldır", en: "Remove PDF Password" }],
      ] },
      { name: "password", label: { tr: "Parola", en: "Password" }, type: "password", placeholder: { tr: "Güçlü bir parola girin", en: "Enter password" } },
    ],
  },
  {
    id: "pdf_rotate", cat: "pdf", icon: "rotate",
    title: { tr: "PDF Sayfa Döndür", en: "Rotate PDF Pages" },
    desc: { tr: "Ters veya yan taranmış PDF sayfalarını 90°, 180° veya 270° çevirin.", en: "Fix sideways or upside-down PDF pages by rotating 90°, 180°, or 270°." },
    keywords: "pdf dondur cevir rotate yan ters orientation",
    multiple: true, filter: "PDF (*.pdf)", accept: ".pdf",
    fields: [
      { name: "angle", label: { tr: "Döndürme Açısı", en: "Rotation Angle" }, type: "select", value: "90", options: [
        ["90", { tr: "90° Saat yönünde", en: "90° Clockwise" }],
        ["180", { tr: "180° Ters çevir", en: "180° Upside-down" }],
        ["270", { tr: "90° Sola (270°)", en: "90° Counter-clockwise (270°)" }],
      ] },
      { name: "pages", label: { tr: "Sayfalar (Boş = Tümü)", en: "Pages (Blank = All)" }, type: "text", placeholder: { tr: "Örn: 1, 3-5", en: "e.g. 1, 3-5" } },
    ],
  },
  {
    id: "pdf_from_images", cat: "pdf", icon: "image",
    title: { tr: "Görsellerden PDF Yap", en: "Images to PDF" },
    desc: { tr: "JPG, PNG, WEBP fotoğrafları sıralı şekilde tek PDF belgesine dönüştürün.", en: "Convert JPG, PNG, or WebP images into an ordered multi-page PDF." },
    keywords: "jpg png resim gorsel pdf yap olustur image to pdf photos",
    multiple: true, reorder: true, filter: "Images (*.png;*.jpg;*.jpeg;*.webp;*.bmp)", accept: "image/*",
    fields: [
      { name: "page_size", label: { tr: "Sayfa Düzeni", en: "Page Layout" }, type: "select", value: "fit", options: [
        ["fit", { tr: "Görsel Boyutuna Uydur", en: "Fit Page to Image" }],
        ["a4_auto", { tr: "A4 (Otomatik Dikey/Yatay)", en: "A4 (Auto Portrait/Landscape)" }],
        ["a4", { tr: "A4 Dikey Ortala", en: "A4 Portrait Centered" }],
      ] },
      { name: "output_name", label: { tr: "PDF Adı", en: "PDF Name" }, type: "text", placeholder: { tr: "gorsellerden_pdf", en: "images_to_pdf" } },
    ],
  },
  {
    id: "pdf_to_images", cat: "pdf", icon: "image",
    title: { tr: "PDF → Görsele Çevir", en: "PDF to Images" },
    desc: { tr: "PDF sayfalarını yüksek çözünürlüklü PNG, JPG veya WebP olarak dışa aktarın.", en: "Render PDF pages into crisp PNG, JPG, or WebP images at up to 300 DPI." },
    keywords: "pdf png jpg webp resim gorsel cevir export render",
    multiple: false, filter: "PDF (*.pdf)", accept: ".pdf",
    fields: [
      { name: "fmt", label: { tr: "Format", en: "Format" }, type: "select", value: "png", options: [
        ["png", { tr: "PNG (Kayıpsız)", en: "PNG (Lossless)" }],
        ["jpg", { tr: "JPG (Daha küçük)", en: "JPG (Smaller)" }],
        ["webp", { tr: "WebP (Modern)", en: "WebP (Compact)" }],
      ] },
      { name: "dpi", label: { tr: "Çözünürlük (DPI)", en: "Resolution (DPI)" }, type: "select", value: "200", options: [
        ["150", { tr: "150 DPI (Standart)", en: "150 DPI (Standard)" }],
        ["200", { tr: "200 DPI (Yüksek)", en: "200 DPI (High)" }],
        ["300", { tr: "300 DPI (Baskı Kalitesi)", en: "300 DPI (Print Quality)" }],
      ] },
      { name: "pages", label: { tr: "Sayfalar (Boş = Tümü)", en: "Pages (Blank = All)" }, type: "text", placeholder: { tr: "Örn: 1-3, 5", en: "e.g. 1-3, 5" } },
    ],
  },
  {
    id: "pdf_extract_text", cat: "pdf", icon: "text",
    title: { tr: "PDF Metin Çıkar", en: "Extract PDF Text" },
    desc: { tr: "PDF içindeki tüm metinleri anında kopyalayın veya .txt olarak kaydedin.", en: "Extract selectable text from any PDF to copy or save as a .txt file." },
    keywords: "pdf metin yazi cikar txt text copy extract",
    multiple: false, filter: "PDF (*.pdf)", accept: ".pdf",
    fields: [{ name: "save_txt", label: { tr: ".txt dosyası olarak da kaydet", en: "Also save as a .txt file" }, type: "checkbox", value: true }],
  },
  {
    id: "pdf_watermark", cat: "pdf", icon: "stamp",
    title: { tr: "PDF Filigran (Damga) Ekle", en: "Watermark PDF" },
    desc: { tr: "Kimlik veya belge paylaşırken 'Sadece X Kurumu İçindir' gibi çapraz damga ekleyin.", en: "Stamp custom diagonal or horizontal text watermarks across PDF pages." },
    keywords: "pdf filigran damga watermark gizli kimlik ikametgah stamp confidential",
    multiple: true, filter: "PDF (*.pdf)", accept: ".pdf",
    fields: [
      { name: "text", label: { tr: "Filigran Metni", en: "Watermark Text" }, type: "text", value: { tr: "GİZLİ • SADECE İLGİLİ KURUM İÇİNDİR", en: "CONFIDENTIAL • FOR AUTHORIZED USE ONLY" }, full: true },
      { name: "opacity", label: { tr: "Saydamlık (0.1 - 0.8)", en: "Opacity (0.1 - 0.8)" }, type: "number", value: 0.25, step: 0.05, min: 0.05, max: 0.85 },
      { name: "font_size", label: { tr: "Yazı Boyutu", en: "Font Size" }, type: "number", value: 36, min: 10, max: 120 },
      { name: "angle", label: { tr: "Açı", en: "Angle" }, type: "select", value: "45", options: [
        ["45", { tr: "45° Çapraz", en: "45° Diagonal" }],
        ["0", { tr: "0° Yatay", en: "0° Horizontal" }],
      ] },
    ],
  },

  // ============ VIDEO (7) ============
  {
    id: "video_trim", cat: "video", icon: "scissors", wide: true, needsFfmpeg: true,
    title: { tr: "Video Kırp (Kayıpsız)", en: "Trim Video" },
    desc: { tr: "Canlı önizleme ile MP4/MKV videoları sıfır kalite kaybıyla saniyeler içinde kesin.", en: "Cut MP4/MKV/MOV clips with a live player — instant lossless or frame-accurate." },
    keywords: "video mp4 kirp kes trim cut clip kayipsiz lossless",
    multiple: false, preview: "video", filter: "Video (*.mp4;*.mkv;*.mov;*.webm;*.avi)", accept: "video/*",
    fields: [
      { name: "start", label: { tr: "Başlangıç (SS veya DD:SS)", en: "Start (SS or MM:SS)" }, type: "text", placeholder: "00:00:00" },
      { name: "end", label: { tr: "Bitiş (SS veya DD:SS)", en: "End (SS or MM:SS)" }, type: "text", placeholder: "00:00:15" },
      { name: "mode", label: { tr: "Kesim Modu", en: "Trim Mode" }, type: "select", value: "lossless", options: [
        ["lossless", { tr: "Kayıpsız & Anında (-c copy)", en: "Lossless & Instant (Stream Copy)" }],
        ["precise", { tr: "Kare Hassasiyetli (Yeniden Kodla)", en: "Frame-Accurate (Re-encode)" }],
      ] },
    ],
  },
  {
    id: "video_merge", cat: "video", icon: "merge", needsFfmpeg: true,
    title: { tr: "Video Birleştir", en: "Merge Videos" },
    desc: { tr: "Birden fazla videoyu sıralayıp kayıpsız veya farklı çözünürlüklerde uyumlu birleştirin.", en: "Join multiple videos in order — fast lossless or auto-normalized compatible merge." },
    keywords: "video mp4 birlestir merge concat join",
    multiple: true, reorder: true, filter: "Video (*.mp4;*.mkv;*.mov;*.webm;*.avi)", accept: "video/*",
    fields: [
      { name: "mode", label: { tr: "Birleştirme Modu", en: "Merge Mode" }, type: "select", value: "lossless", options: [
        ["lossless", { tr: "Kayıpsız (Aynı format/çözünürlükler)", en: "Lossless (Same resolution & codec)" }],
        ["reencode", { tr: "Uyumlu Birleştir (Farklı videolar için)", en: "Compatible Merge (Any resolutions/codecs)" }],
      ] },
      { name: "output_name", label: { tr: "Çıktı Adı", en: "Output Name" }, type: "text", placeholder: { tr: "birlesmis_video", en: "merged_video" } },
    ],
  },
  {
    id: "video_compress", cat: "video", icon: "compress", needsFfmpeg: true,
    title: { tr: "Video Sıkıştır", en: "Compress Video" },
    desc: { tr: "WhatsApp / E-posta için büyük videoların boyutunu uyumlu H.264 ile küçültün.", en: "Shrink large videos into universally compatible H.264 MP4 for easy sharing." },
    keywords: "video mp4 sikistir kucult whatsapp compress shrink h264",
    multiple: false, filter: "Video (*.mp4;*.mkv;*.mov;*.avi;*.webm)", accept: "video/*",
    fields: [
      { name: "preset", label: { tr: "Kalite / Boyut Dengesi", en: "Quality / Size Preset" }, type: "select", value: "balanced", options: [
        ["high", { tr: "Yüksek Kalite (CRF 20)", en: "High Quality (CRF 20)" }],
        ["balanced", { tr: "Dengeli (CRF 25)", en: "Balanced (CRF 25)" }],
        ["small", { tr: "En Küçük Boyut (CRF 30)", en: "Smallest Size (CRF 30)" }],
      ] },
      { name: "resolution", label: { tr: "Çözünürlük", en: "Max Resolution" }, type: "select", value: "keep", options: [
        ["keep", { tr: "Orijinali Koru", en: "Keep Original" }],
        ["1080", { tr: "Maks. 1080p", en: "Max 1080p" }],
        ["720", { tr: "Maks. 720p", en: "Max 720p" }],
        ["480", { tr: "Maks. 480p", en: "Max 480p" }],
      ] },
    ],
  },
  {
    id: "video_to_gif", cat: "video", icon: "video", wide: true, needsFfmpeg: true,
    title: { tr: "Video → GIF Yap", en: "Video to GIF" },
    desc: { tr: "Videonun seçtiğiniz kesitini canlı renk paletli akıcı GIF'e dönüştürün.", en: "Turn any video clip into a crisp, palette-optimized animated GIF." },
    keywords: "video mp4 gif cevir animasyon animated",
    multiple: false, preview: "video", filter: "Video (*.mp4;*.mkv;*.mov;*.webm)", accept: "video/*",
    fields: [
      { name: "start", label: { tr: "Başlangıç", en: "Start" }, type: "text", placeholder: "00:00:00" },
      { name: "end", label: { tr: "Bitiş", en: "End" }, type: "text", placeholder: "00:00:05" },
      { name: "fps", label: { tr: "FPS", en: "Frame Rate" }, type: "select", value: "15", options: [["10", "10 FPS"], ["15", { tr: "15 FPS (Önerilen)", en: "15 FPS (Recommended)" }], ["20", "20 FPS"]] },
      { name: "width", label: { tr: "Genişlik (px)", en: "Width (px)" }, type: "select", value: "480", options: [["360", "360 px"], ["480", "480 px"], ["640", "640 px"], ["800", "800 px"]] },
    ],
  },
  {
    id: "video_audio_ops", cat: "video", icon: "audio", needsFfmpeg: true,
    title: { tr: "Videodan Ses Ayır / Sessize Al", en: "Extract Audio / Mute Video" },
    desc: { tr: "Videonun sesini MP3/WAV olarak çıkarın veya videoyu kayıpsız sessize alın.", en: "Rip MP3/WAV audio from any video or strip the audio track losslessly." },
    keywords: "video mp3 wav ses cikar ayir mute sessiz extract audio",
    multiple: false, filter: "Video (*.mp4;*.mkv;*.mov;*.webm;*.avi)", accept: "video/*",
    fields: [
      { name: "action", label: { tr: "İşlem", en: "Action" }, type: "select", value: "extract_mp3", options: [
        ["extract_mp3", { tr: "Sesi MP3 Olarak Çıkar", en: "Extract Audio as MP3" }],
        ["extract_wav", { tr: "Sesi WAV Olarak Çıkar", en: "Extract Audio as WAV" }],
        ["mute", { tr: "Videonun Sesini Sil (Kayıpsız)", en: "Mute Video (Lossless)" }],
      ] },
    ],
  },
  {
    id: "video_convert", cat: "video", icon: "swap", needsFfmpeg: true,
    title: { tr: "Video Format Dönüştür", en: "Convert Video Format" },
    desc: { tr: "MP4, MKV, MOV ve WebM formatları arasında temiz ve uyumlu dönüşüm yapın.", en: "Convert cleanly between MP4, MKV, MOV, and WebM formats." },
    keywords: "video format cevir donustur convert mp4 mkv mov webm",
    multiple: false, filter: "Video (*.mp4;*.mkv;*.mov;*.webm;*.avi)", accept: "video/*",
    fields: [
      { name: "fmt", label: { tr: "Hedef Format", en: "Target Format" }, type: "select", value: "mp4", options: [
        ["mp4", "MP4 (H.264)"],
        ["mkv", "MKV"],
        ["mov", "MOV"],
        ["webm", "WebM (VP9)"],
      ] },
    ],
  },
  {
    id: "video_speed", cat: "video", icon: "gauge", needsFfmpeg: true,
    title: { tr: "Video Hız & Döndür", en: "Video Speed & Rotate" },
    desc: { tr: "Videoları hızlandırın/yavaşlatın (0.25x–4x) veya yan çekilmiş videoları düzeltin.", en: "Speed up or slow down videos (0.25x–4x) with synced audio, or rotate/flip." },
    keywords: "video hiz hizlandir yavaslat speed slow fast dondur rotate flip transpose",
    multiple: false, filter: "Video (*.mp4;*.mkv;*.mov;*.webm;*.avi)", accept: "video/*",
    fields: [
      { name: "speed", label: { tr: "Oynatma Hızı (0.25x - 4.0x)", en: "Playback Speed (0.25x - 4.0x)" }, type: "number", value: 1.5, min: 0.25, max: 4.0, step: 0.25 },
      { name: "transform", label: { tr: "Döndürme / Aynalama", en: "Rotate / Flip" }, type: "select", value: "none", options: [
        ["none", { tr: "Değiştirme", en: "No Rotation" }],
        ["rot90", { tr: "90° Sağa Döndür", en: "Rotate 90° Clockwise" }],
        ["rot270", { tr: "90° Sola Döndür", en: "Rotate 90° Counter-clockwise" }],
        ["rot180", { tr: "180° Ters Çevir", en: "Rotate 180°" }],
        ["flip_h", { tr: "Yatay Aynala", en: "Flip Horizontal" }],
        ["flip_v", { tr: "Dikey Aynala", en: "Flip Vertical" }],
      ] },
    ],
  },

  // ============ AUDIO (5) ============
  {
    id: "audio_trim", cat: "audio", icon: "scissors", needsFfmpeg: true,
    title: { tr: "Ses / MP3 Kırp", en: "Trim Audio / MP3" },
    desc: { tr: "Canlı ses oynatıcı üzerinden MP3, WAV, FLAC, OGG ve M4A dosyalarını kırpın.", en: "Trim MP3, WAV, FLAC, OGG, or M4A tracks using a built-in audio player." },
    keywords: "mp3 wav ses kirp kes trim cut ringtone zil sesi",
    multiple: false, preview: "audio", filter: "Audio (*.mp3;*.wav;*.m4a;*.ogg;*.flac;*.aac)", accept: "audio/*",
    fields: [
      { name: "start", label: { tr: "Başlangıç", en: "Start" }, type: "text", placeholder: "00:00:00" },
      { name: "end", label: { tr: "Bitiş", en: "End" }, type: "text", placeholder: "00:00:30" },
      { name: "mode", label: { tr: "Mod", en: "Mode" }, type: "select", value: "lossless", options: [
        ["lossless", { tr: "Kayıpsız Kırpma", en: "Lossless Trim" }],
        ["reencode", { tr: "Yeniden Kodla (Hassas)", en: "Re-encode (Exact)" }],
      ] },
    ],
  },
  {
    id: "audio_merge", cat: "audio", icon: "merge", needsFfmpeg: true,
    title: { tr: "Ses / MP3 Birleştir", en: "Merge Audio Files" },
    desc: { tr: "Farklı formatlardaki ses kayıtlarını sırayla tek dosyada birleştirin.", en: "Join multiple audio tracks sequentially into a single clean file." },
    keywords: "mp3 ses birlestir merge concat join audio",
    multiple: true, reorder: true, filter: "Audio (*.mp3;*.wav;*.m4a;*.ogg;*.flac)", accept: "audio/*",
    fields: [
      { name: "fmt", label: { tr: "Çıktı Formatı", en: "Output Format" }, type: "select", value: "mp3", options: [
        ["mp3", "MP3 (192 kbps)"],
        ["wav", { tr: "WAV (Kayıpsız)", en: "WAV (Lossless)" }],
        ["m4a", "M4A (AAC)"],
        ["flac", { tr: "FLAC (Kayıpsız)", en: "FLAC (Lossless)" }],
      ] },
      { name: "output_name", label: { tr: "Çıktı Adı", en: "Output Name" }, type: "text", placeholder: { tr: "birlesmis_ses", en: "merged_audio" } },
    ],
  },
  {
    id: "audio_convert", cat: "audio", icon: "swap", needsFfmpeg: true,
    title: { tr: "Ses Format Dönüştür", en: "Convert Audio Format" },
    desc: { tr: "MP3, WAV, FLAC, OGG ve M4A arasında toplu format dönüşümü yapın.", en: "Batch-convert audio files between MP3, WAV, FLAC, OGG, and M4A." },
    keywords: "ses mp3 wav flac ogg m4a cevir donustur convert audio",
    multiple: true, filter: "Audio (*.mp3;*.wav;*.m4a;*.ogg;*.flac;*.aac)", accept: "audio/*",
    fields: [
      { name: "fmt", label: { tr: "Hedef Format", en: "Target Format" }, type: "select", value: "mp3", options: [
        ["mp3", "MP3"], ["wav", "WAV"], ["flac", "FLAC"], ["m4a", "M4A"], ["ogg", "OGG"],
      ] },
      { name: "bitrate", label: { tr: "Bit Hızı", en: "Bitrate" }, type: "select", value: "192k", enableWhen: { field: "fmt", in: ["mp3", "m4a", "ogg"] }, options: [
        ["128k", "128 kbps"],
        ["192k", "192 kbps"],
        ["256k", "256 kbps"],
        ["320k", { tr: "320 kbps (Yüksek)", en: "320 kbps (High)" }],
      ] },
    ],
  },
  {
    id: "audio_adjust", cat: "audio", icon: "sliders", needsFfmpeg: true,
    title: { tr: "Ses Seviyesi & Hız Ayarla", en: "Adjust Volume & Speed" },
    desc: { tr: "Kısık kayıtların sesini yükseltin (dB) veya konuşma/müzik hızını ayarlayın.", en: "Boost or lower volume (dB) and adjust playback speed (0.25x–4x)." },
    keywords: "ses yukselt volume desibel db hiz speed yavaslat boost",
    multiple: false, filter: "Audio (*.mp3;*.wav;*.m4a;*.ogg;*.flac)", accept: "audio/*",
    fields: [
      { name: "volume_db", label: { tr: "Ses Değişimi (dB, -30 ile +30)", en: "Volume Gain (dB, -30 to +30)" }, type: "number", value: 3, min: -30, max: 30, step: 1 },
      { name: "speed", label: { tr: "Hız Çarpanı (0.25x - 4.0x)", en: "Speed Multiplier (0.25x - 4.0x)" }, type: "number", value: 1.0, min: 0.25, max: 4.0, step: 0.05 },
    ],
  },
  {
    id: "audio_normalize", cat: "audio", icon: "wave", needsFfmpeg: true,
    title: { tr: "Ses Normalleştir & Sessizlik Sil", en: "Normalize & Trim Silence" },
    desc: { tr: "Ses kayıtlarını EBU R128 standardında dengeleyin ve baş/son sessizlikleri kırpın.", en: "Apply broadcast EBU R128 loudness normalization and optionally trim silence." },
    keywords: "ses normal normalize loudnorm lufs sessizlik silence podcast voice",
    multiple: true, filter: "Audio (*.mp3;*.wav;*.m4a;*.ogg;*.flac)", accept: "audio/*",
    fields: [
      { name: "target_lufs", label: { tr: "Hedef Ses Seviyesi (LUFS)", en: "Target Loudness (LUFS)" }, type: "select", value: "-16", options: [
        ["-14", { tr: "-14 LUFS (YouTube / Spotify)", en: "-14 LUFS (YouTube / Spotify)" }],
        ["-16", { tr: "-16 LUFS (Podcast / Ses Kaydı)", en: "-16 LUFS (Podcast / Voice)" }],
        ["-23", { tr: "-23 LUFS (Yayın Standardı)", en: "-23 LUFS (Broadcast EBU)" }],
      ] },
      { name: "trim_silence", label: { tr: "Başındaki ve sonundaki sessizlikleri otomatik kırp", en: "Automatically trim leading & trailing silence" }, type: "checkbox", value: true },
    ],
  },

  // ============ IMAGE (6) ============
  {
    id: "img_convert", cat: "image", icon: "swap",
    title: { tr: "Görsel Format Dönüştür", en: "Convert Image Format" },
    desc: { tr: "PNG, JPG, WebP, BMP ve Windows ikonu (ICO) arasında toplu dönüşüm.", en: "Batch-convert images between WebP, PNG, JPG, BMP, and multi-size ICO." },
    keywords: "resim gorsel image png jpg webp ico bmp cevir donustur convert",
    multiple: true, filter: "Images (*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.tiff)", accept: "image/*",
    fields: [
      { name: "fmt", label: { tr: "Hedef Format", en: "Target Format" }, type: "select", value: "webp", options: [
        ["webp", { tr: "WebP (Web İçin En Hafif)", en: "WebP (Smallest for Web)" }],
        ["png", "PNG"],
        ["jpg", "JPG"],
        ["ico", { tr: "ICO (Windows İkonu)", en: "ICO (App Icon)" }],
        ["bmp", "BMP"],
      ] },
      { name: "quality", label: { tr: "Kalite (JPG / WebP)", en: "Quality (JPG / WebP)" }, type: "number", value: 90, min: 20, max: 100, enableWhen: { field: "fmt", in: ["jpg", "webp"] } },
    ],
  },
  {
    id: "img_compress", cat: "image", icon: "compress",
    title: { tr: "Görsel Sıkıştır & Boyutlandır", en: "Compress & Resize Images" },
    desc: { tr: "Şeffaflığı koruyarak dosya boyutunu düşürün ve maksimum genişliği ayarlayın.", en: "Shrink image file sizes (preserving PNG transparency) and resize max width." },
    keywords: "resim gorsel image sikistir boyutlandir resize compress kucult optimize",
    multiple: true, filter: "Images (*.png;*.jpg;*.jpeg;*.webp)", accept: "image/*",
    fields: [
      { name: "out_format", label: { tr: "Çıktı Formatı", en: "Output Format" }, type: "select", value: "keep", options: [
        ["keep", { tr: "Orijinal Formatı Koru (PNG Şeffaflığı Korur)", en: "Keep Original Format (Preserves PNG Alpha)" }],
        ["webp", { tr: "WebP'ye Çevir (En İyi Sıkıştırma)", en: "Convert to WebP (Best Ratio)" }],
        ["jpg", { tr: "JPG'ye Çevir", en: "Convert to JPG" }],
      ] },
      { name: "quality", label: { tr: "Kalite (%15 - %98)", en: "Quality (15% - 98%)" }, type: "number", value: 78, min: 15, max: 98 },
      { name: "max_width", label: { tr: "Maks. Genişlik px (0 = Değiştirme)", en: "Max Width px (0 = Original)" }, type: "number", value: 0, min: 0, max: 12000 },
    ],
  },
  {
    id: "img_strip_exif", cat: "image", icon: "shield",
    title: { tr: "EXIF & Konum Verisi Temizle", en: "Strip EXIF & GPS Metadata" },
    desc: { tr: "Fotoğraflardaki gizli GPS koordinatı, kamera modeli ve meta verileri tamamen silin.", en: "Wipe hidden GPS coordinates, camera model, and PNG text metadata before sharing." },
    keywords: "exif gps konum metadata gizlilik privacy temizle sil strip scrub photo",
    multiple: true, filter: "Images (*.jpg;*.jpeg;*.png;*.webp)", accept: "image/*",
    fields: [],
  },
  {
    id: "img_transform", cat: "image", icon: "rotate",
    title: { tr: "Görsel Döndür & Aynala", en: "Rotate & Flip Images" },
    desc: { tr: "Görselleri toplu olarak yüksek kalitede döndürün veya yatay/dikey ters çevirin.", en: "Batch-rotate or mirror images horizontally or vertically with high quality." },
    keywords: "resim gorsel image dondur cevir aynala flip mirror rotate",
    multiple: true, filter: "Images (*.png;*.jpg;*.jpeg;*.webp)", accept: "image/*",
    fields: [
      { name: "action", label: { tr: "Dönüşüm", en: "Transform" }, type: "select", value: "rot90", options: [
        ["rot90", { tr: "90° Sağa Döndür", en: "Rotate 90° Clockwise" }],
        ["rot270", { tr: "90° Sola Döndür", en: "Rotate 90° Counter-clockwise" }],
        ["rot180", { tr: "180° Döndür", en: "Rotate 180°" }],
        ["flip_h", { tr: "Yatay Aynala", en: "Flip Horizontal" }],
        ["flip_v", { tr: "Dikey Aynala", en: "Flip Vertical" }],
      ] },
    ],
  },
  {
    id: "img_watermark", cat: "image", icon: "stamp",
    title: { tr: "Görsel Filigran & Filtre", en: "Watermark & Filter Images" },
    desc: { tr: "Fotoğraflara çapraz veya köşe damgası ekleyin; siyah-beyaz veya keskinleştirme uygulayın.", en: "Stamp custom text watermarks and apply grayscale, auto-contrast, or sharpen." },
    keywords: "resim gorsel image filigran damga watermark grayscale filter sharpen",
    multiple: true, filter: "Images (*.png;*.jpg;*.jpeg;*.webp)", accept: "image/*",
    fields: [
      { name: "text", label: { tr: "Filigran Metni (Opsiyonel)", en: "Watermark Text (Optional)" }, type: "text", placeholder: { tr: "Örn: © 2026 Gizli", en: "e.g. © 2026 Draft" }, full: true },
      { name: "position", label: { tr: "Konum", en: "Position" }, type: "select", value: "diagonal", options: [
        ["diagonal", { tr: "Çapraz Orta", en: "Diagonal Center" }],
        ["center", { tr: "Yatay Orta", en: "Center" }],
        ["bottom_right", { tr: "Sağ Alt Köşe", en: "Bottom Right" }],
        ["bottom_left", { tr: "Sol Alt Köşe", en: "Bottom Left" }],
        ["top_right", { tr: "Sağ Üst Köşe", en: "Top Right" }],
      ] },
      { name: "color", label: { tr: "Metin Rengi", en: "Text Color" }, type: "select", value: "white", options: [
        ["white", { tr: "Beyaz", en: "White" }],
        ["black", { tr: "Koyu Siyah", en: "Dark Slate" }],
        ["red", { tr: "Kırmızı", en: "Red" }],
      ] },
      { name: "opacity", label: { tr: "Saydamlık (0.1 - 0.95)", en: "Opacity (0.1 - 0.95)" }, type: "number", value: 0.4, min: 0.1, max: 0.95, step: 0.05 },
      { name: "effect", label: { tr: "Hızlı Filtre", en: "Quick Filter" }, type: "select", value: "none", options: [
        ["none", { tr: "Yok", en: "None" }],
        ["grayscale", { tr: "Siyah & Beyaz", en: "Grayscale" }],
        ["autocontrast", { tr: "Otomatik Kontrast", en: "Auto-Contrast" }],
        ["sharpen", { tr: "Keskinleştir", en: "Sharpen" }],
      ] },
    ],
  },
  {
    id: "img_crop", cat: "image", icon: "crop", wide: true,
    title: { tr: "Görsel Kırp (En-Boy Oranı)", en: "Crop Images" },
    desc: { tr: "Canlı önizleme ile 1:1, 16:9, 4:3, 9:16 oranlarında veya özel kenar paylarıyla kırpın.", en: "Crop images with a live visual guide using preset ratios (1:1, 16:9, 9:16) or custom margins." },
    keywords: "resim gorsel image kirp kes crop aspect ratio 16:9 1:1 square",
    multiple: true, preview: "image_crop", filter: "Images (*.png;*.jpg;*.jpeg;*.webp)", accept: "image/*",
    fields: [
      { name: "ratio", label: { tr: "Kırpma Oranı", en: "Aspect Ratio" }, type: "select", value: "1:1", options: [
        ["1:1", { tr: "1:1 Kare (Profil / Instagram)", en: "1:1 Square" }],
        ["16:9", { tr: "16:9 Geniş Ekran (YouTube)", en: "16:9 Widescreen" }],
        ["4:3", "4:3"],
        ["3:2", "3:2"],
        ["4:5", { tr: "4:5 Dikey Gönderi", en: "4:5 Portrait" }],
        ["9:16", { tr: "9:16 Hikaye / Shorts", en: "9:16 Vertical" }],
        ["custom", { tr: "Özel Kenar Payı (%)", en: "Custom Margins (%)" }],
      ] },
      { name: "anchor", label: { tr: "Hizalama", en: "Anchor" }, type: "select", value: "center", showWhen: { field: "ratio", neq: "custom" }, options: [
        ["center", { tr: "Ortala", en: "Center" }],
        ["top", { tr: "Üst", en: "Top" }],
        ["bottom", { tr: "Alt", en: "Bottom" }],
        ["left", { tr: "Sol", en: "Left" }],
        ["right", { tr: "Sağ", en: "Right" }],
      ] },
      { name: "left_pct", label: { tr: "Sol Kesim (%)", en: "Left Trim (%)" }, type: "number", value: 10, min: 0, max: 90, showWhen: { field: "ratio", eq: "custom" } },
      { name: "right_pct", label: { tr: "Sağ Kesim (%)", en: "Right Trim (%)" }, type: "number", value: 10, min: 0, max: 90, showWhen: { field: "ratio", eq: "custom" } },
      { name: "top_pct", label: { tr: "Üst Kesim (%)", en: "Top Trim (%)" }, type: "number", value: 10, min: 0, max: 90, showWhen: { field: "ratio", eq: "custom" } },
      { name: "bottom_pct", label: { tr: "Alt Kesim (%)", en: "Bottom Trim (%)" }, type: "number", value: 10, min: 0, max: 90, showWhen: { field: "ratio", eq: "custom" } },
    ],
  },

  // ============ PRIVACY & UTILS (6) ============
  {
    id: "file_encrypt", cat: "privacy", icon: "lock",
    title: { tr: "AES-256 Dosya Kasası", en: "AES-256 File Vault" },
    desc: { tr: "Herhangi bir dosyayı akışlı AES-256-GCM ile şifreleyin (.lmill) veya çözün.", en: "Encrypt any file (even multi-GB) with streaming AES-256-GCM (.lmill) or decrypt it." },
    keywords: "dosya sifrele kasa aes gizli kilitle coz lmill lvault encrypt decrypt vault",
    multiple: true, filter: "All Files (*.*)", accept: "*/*",
    fields: [
      { name: "action", label: { tr: "İşlem", en: "Action" }, type: "select", value: "encrypt", options: [
        ["encrypt", { tr: "Dosyaları Şifrele (.lmill)", en: "Encrypt Files (.lmill)" }],
        ["decrypt", { tr: "Şifreli Dosyayı Çöz (.lmill)", en: "Decrypt Vault File (.lmill)" }],
      ] },
      { name: "password", label: { tr: "Kasa Parolası", en: "Vault Password" }, type: "password", placeholder: { tr: "Unutmayacağınız güçlü parola", en: "Enter a strong passphrase" } },
    ],
  },
  {
    id: "qr_generate", cat: "privacy", icon: "qr",
    title: { tr: "Çevrimdışı QR Kod Üretici", en: "Offline QR Generator" },
    desc: { tr: "Wi-Fi, IBAN, web bağlantısı veya metin için internetsiz yüksek kaliteli QR üretin.", en: "Generate crisp PNG QR codes for URLs, Wi-Fi networks, IBANs, or text offline." },
    keywords: "qr kod code olustur uret wifi iban barkod barcode",
    noFiles: true, qrPresets: true,
    fields: [
      { name: "content", label: { tr: "QR İçeriği (Metin, URL, IBAN, Wi-Fi)", en: "QR Payload (Text, URL, IBAN, Wi-Fi)" }, type: "textarea", placeholder: { tr: "https://... veya TR00 0000 ...", en: "https://... or WIFI:T:WPA;S:Network;P:Password;;" }, full: true },
      { name: "box_size", label: { tr: "Boyut Ölçeği (4-20)", en: "Scale (4-20)" }, type: "number", value: 10, min: 4, max: 20 },
      { name: "save_file", label: { tr: "PNG olarak çıktı klasörüne de kaydet", en: "Also save PNG to output folder" }, type: "checkbox", value: true },
    ],
  },
  {
    id: "password_gen", cat: "privacy", icon: "key",
    title: { tr: "Güçlü Parola Üretici", en: "Password Generator" },
    desc: { tr: "Kriptografik rastgelelikle yüksek entropili güvenli parolalar oluşturun.", en: "Generate cryptographically secure, high-entropy passwords locally." },
    keywords: "sifre parola uretici password generator guvenli random secret",
    noFiles: true,
    fields: [
      { name: "length", label: { tr: "Parola Uzunluğu (6-128)", en: "Length (6-128)" }, type: "number", value: 20, min: 6, max: 128 },
      { name: "upper", label: { tr: "Büyük Harf (A-Z)", en: "Uppercase (A-Z)" }, type: "checkbox", value: true },
      { name: "lower", label: { tr: "Küçük Harf (a-z)", en: "Lowercase (a-z)" }, type: "checkbox", value: true },
      { name: "digits", label: { tr: "Rakam (0-9)", en: "Numbers (0-9)" }, type: "checkbox", value: true },
      { name: "symbols", label: { tr: "Sembol (!@#$)", en: "Symbols (!@#$)" }, type: "checkbox", value: true },
      { name: "no_ambiguous", label: { tr: "Karışan karakterleri çıkar (I, l, 1, O, 0)", en: "Exclude ambiguous (I, l, 1, O, 0)" }, type: "checkbox", value: false },
    ],
  },
  {
    id: "file_hash", cat: "privacy", icon: "hash",
    title: { tr: "Dosya Hash & Bütünlük Kontrolü", en: "File Hash & Checksum" },
    desc: { tr: "İndirdiğiniz dosyaların MD5, SHA-1, SHA-256 ve SHA-512 imzalarını doğrulayın.", en: "Compute and verify MD5, SHA-1, SHA-256, and SHA-512 checksums." },
    keywords: "hash sha256 sha512 md5 checksum dogrula verify integrity guvenlik",
    multiple: false, filter: "All Files (*.*)", accept: "*/*",
    fields: [
      { name: "compare_hash", label: { tr: "Karşılaştırılacak Hash (Opsiyonel)", en: "Expected Hash to Verify (Optional)" }, type: "text", placeholder: { tr: "Beklenen SHA-256 veya MD5 değerini yapıştırın", en: "Paste expected SHA-256 or MD5 digest" }, full: true },
    ],
  },
  {
    id: "archive_tool", cat: "privacy", icon: "archive",
    title: { tr: "ZIP Arşivle & Çıkar", en: "ZIP Compress & Extract" },
    desc: { tr: "Dosyaları tek ZIP arşivinde paketleyin veya ZIP arşivlerini güvenle dışa çıkarın.", en: "Pack multiple files into a ZIP archive or safely extract ZIP files locally." },
    keywords: "zip unzip arsiv sikistir cikar archive compress extract",
    multiple: true, filter: "All Files (*.*)", accept: "*/*",
    fields: [
      { name: "action", label: { tr: "İşlem", en: "Action" }, type: "select", value: "zip", options: [
        ["zip", { tr: "Dosyaları ZIP Olarak Paketle", en: "Compress Files into ZIP" }],
        ["unzip", { tr: "ZIP Arşivini Çıkar", en: "Extract ZIP Archive" }],
      ] },
      { name: "output_name", label: { tr: "ZIP Dosya Adı", en: "Archive Name" }, type: "text", placeholder: { tr: "arsiv", en: "archive" }, enableWhen: { field: "action", eq: "zip" } },
      { name: "level", label: { tr: "Sıkıştırma", en: "Compression" }, type: "select", value: "6", enableWhen: { field: "action", eq: "zip" }, options: [
        ["0", { tr: "Depola (Hızlı / Sıkıştırmasız)", en: "Store (Fastest / No compression)" }],
        ["6", { tr: "Standart (Önerilen)", en: "Standard (Recommended)" }],
        ["9", { tr: "Maksimum", en: "Maximum" }],
      ] },
    ],
  },
  {
    id: "text_studio", cat: "privacy", icon: "code", wide: true,
    title: { tr: "JSON / Base64 / Metin Stüdyosu", en: "JSON / Base64 / Text Studio" },
    desc: { tr: "JSON biçimlendir, Base64 & URL kodla/çöz, satır sırala, UUID ve Unix zaman dönüştür.", en: "Format JSON, encode/decode Base64 & URL, sort/dedupe lines, generate UUIDs & timestamps." },
    keywords: "json base64 url decode encode metin kelime sayaci format uuid timestamp unix",
    noFiles: true, clientOnly: true,
    fields: [],
  },
];

// Helpers
const $ = (sel) => document.querySelector(sel);

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function normalizeSearch(str) {
  return (str || "")
    .toLocaleLowerCase("tr-TR")
    .replace(/ğ/g, "g").replace(/ü/g, "u").replace(/ş/g, "s")
    .replace(/ı/g, "i").replace(/ö/g, "o").replace(/ç/g, "c");
}

function formatBytes(bytes) {
  if (!bytes || bytes <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / Math.pow(1024, i)).toFixed(i === 0 ? 0 : 2)} ${units[i]}`;
}

function formatTimeSec(sec) {
  const s = Math.max(0, sec || 0);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const r = (s % 60).toFixed(1).padStart(4, "0");
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${r}`;
}

function formatMetaBadge(meta) {
  if (!meta) return "";
  if (meta.type === "pdf" && meta.pages) {
    const base = T().pagesUnit(meta.pages);
    return meta.encrypted ? `${base} • ${T().encryptedBadge}` : base;
  }
  if (meta.type === "image" && meta.width && meta.height) {
    return `${meta.width}×${meta.height}`;
  }
  if (meta.type === "media" && meta.duration > 0) {
    const dur = formatTimeSec(meta.duration).replace(/^00:/, "");
    return meta.width && meta.height ? `${meta.width}×${meta.height} • ${dur}` : dur;
  }
  return "";
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
      return true;
    } catch {
      return false;
    } finally {
      ta.remove();
    }
  }
}

function utf8ToBase64(str) {
  const bytes = new TextEncoder().encode(str);
  let bin = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    bin += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(bin);
}

function base64ToUtf8(b64) {
  const bin = atob(b64.trim());
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder("utf-8", { fatal: false }).decode(bytes);
}

function toast(msg, type = "info") {
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = msg;
  $("#toastStack").appendChild(el);
  setTimeout(() => {
    el.classList.add("leaving");
    setTimeout(() => el.remove(), 220);
  }, 3200);
}

async function apiPost(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-LV-Token": TOKEN },
    body: JSON.stringify(body),
  });
  let data = {};
  try {
    data = await res.json();
  } catch {
    data = {};
  }
  if (!res.ok || !data.ok) throw new Error(data.error || T().genericError);
  return data;
}

function revealPath(path) {
  apiPost("/api/fs/reveal", { path }).catch(() => {});
}

function openFile(path) {
  apiPost("/api/fs/open", { path }).catch(() => {});
}

async function pickOutputFolder() {
  if (!NATIVE_DIALOGS) {
    revealPath(OUTPUT_DIR);
    return;
  }
  if (PICKING_DIALOG) return;
  PICKING_DIALOG = true;
  try {
    const res = await apiPost("/api/dialog/folder", { initial_dir: OUTPUT_DIR });
    if (res.folder) {
      OUTPUT_DIR = res.folder;
      localStorage.setItem("lv_output_dir", res.folder);
      updateOutPathHint();
      toast(T().outputUpdated, "success");
    }
  } catch {
    revealPath(OUTPUT_DIR);
  } finally {
    PICKING_DIALOG = false;
  }
}

function updateOutPathHint() {
  const el = $("#outPathHint");
  if (el) {
    el.textContent = `${T().outputHintPrefix} ${OUTPUT_DIR}`;
    el.title = T().outputHintTitle;
  }
}

function saveFavorites() {
  localStorage.setItem("lv_favorites", JSON.stringify([...FAVORITES]));
}

function updateCounts() {
  const counts = { all: TOOLS.length, favorites: 0, pdf: 0, video: 0, audio: 0, image: 0, privacy: 0 };
  TOOLS.forEach((t) => {
    if (counts[t.cat] !== undefined) counts[t.cat]++;
    if (FAVORITES.has(t.id)) counts.favorites++;
  });
  Object.entries(counts).forEach(([k, v]) => {
    const el = $(`#count-${k}`);
    if (el) el.textContent = v;
  });
}

function updateThemeIcon(theme, syncNative = true) {
  const svg = $("#themeIcon");
  if (svg) svg.innerHTML = theme === "dark" ? ICONS.sun : ICONS.moon;
  if (syncNative) {
    apiPost("/api/window/theme", { theme }).catch(() => {});
  }
}

function applyLanguageUI() {
  const t = T();
  document.documentElement.lang = LANG;
  document.title = t.windowTitle;

  $("#brandHome").title = t.brandHomeTitle;
  $("#searchInput").placeholder = t.searchPlaceholder;
  $("#outputDirLabel").textContent = t.outputDir;
  $("#outputDirBtn").title = t.outputDirTitle;
  $("#themeBtn").title = t.themeTitle;

  const langBtn = $("#langBtn");
  langBtn.dataset.active = LANG;
  langBtn.title = t.langTitle;
  langBtn.querySelectorAll(".lang-opt").forEach((el) => {
    el.classList.toggle("active", el.dataset.lang === LANG);
  });

  document.querySelectorAll("[data-i18n-cat]").forEach((el) => {
    const key = el.dataset.i18nCat;
    if (t.cats[key]) el.textContent = t.cats[key];
  });

  $("#ffmpegBannerText").textContent = t.ffmpegMissing;
  $("#closeModalBtn").title = `${t.close} (Esc)`;
  $("#cancelBtn").textContent = t.close;

  updateCounts();
  updateOutPathHint();
  renderGrid(false);

  // If a modal is open, live-translate it while preserving user's selected files!
  if (CURRENT_TOOL) {
    const savedFiles = [...SELECTED_FILES];
    openToolModal(CURRENT_TOOL, savedFiles);
  }
}

function toggleLanguage() {
  LANG = LANG === "tr" ? "en" : "tr";
  localStorage.setItem("lv_lang", LANG);
  applyLanguageUI();
}

// Build card DOM nodes once and reuse them for instant <1ms filtering & TR/EN switching
function ensureCardNodes() {
  if (CARD_NODES.size === TOOLS.length) return;
  const grid = $("#toolsGrid");
  const frag = document.createDocumentFragment();
  TOOLS.forEach((tool) => {
    const card = document.createElement("article");
    card.className = "tool-card";
    card.dataset.toolId = tool.id;
    card.innerHTML = `
      <div class="card-top">
        <div class="card-icon cat-${tool.cat}">${ICONS[tool.icon] || ICONS.shield}</div>
        <div class="card-top-right">
          <span class="card-badge"></span>
          <button type="button" class="fav-btn" aria-label="Favorite"></button>
        </div>
      </div>
      <div class="card-title"></div>
      <div class="card-desc"></div>
    `;

    let rect = null;
    let rafId = 0;
    card.addEventListener("mouseenter", () => { rect = card.getBoundingClientRect(); });
    card.addEventListener("mousemove", (e) => {
      if (!rect) rect = card.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      if (!rafId) {
        rafId = requestAnimationFrame(() => {
          card.style.setProperty("--mx", `${x}px`);
          card.style.setProperty("--my", `${y}px`);
          rafId = 0;
        });
      }
    });
    card.addEventListener("mouseleave", () => { rect = null; });

    card.querySelector(".fav-btn").addEventListener("click", (e) => {
      e.stopPropagation();
      if (FAVORITES.has(tool.id)) {
        FAVORITES.delete(tool.id);
        toast(T().favRemoved);
      } else {
        FAVORITES.add(tool.id);
        toast(T().favAdded, "success");
      }
      saveFavorites();
      updateCounts();
      renderGrid(false);
    });

    card.addEventListener("click", () => openToolModal(tool));

    CARD_NODES.set(tool.id, {
      el: card,
      badge: card.querySelector(".card-badge"),
      favBtn: card.querySelector(".fav-btn"),
      title: card.querySelector(".card-title"),
      desc: card.querySelector(".card-desc"),
    });
    frag.appendChild(card);
  });
  grid.appendChild(frag);
}

// Render Tools Grid (in-place DOM reuse: instant, zero flicker, zero layout thrash)
function renderGrid(animate = false) {
  ensureCardNodes();
  const q = normalizeSearch(SEARCH_Q.trim());
  const t = T();
  const visibleIds = [];

  TOOLS.forEach((tool, baseIdx) => {
    const node = CARD_NODES.get(tool.id);
    const isFav = FAVORITES.has(tool.id);

    // Update text & favorite state in-place
    const badgeText = t.badges[tool.cat];
    if (node.badge.textContent !== badgeText) node.badge.textContent = badgeText;
    const titleText = L(tool.title);
    if (node.title.textContent !== titleText) node.title.textContent = titleText;
    const descText = L(tool.desc);
    if (node.desc.textContent !== descText) node.desc.textContent = descText;
    node.favBtn.classList.toggle("is-fav", isFav);
    const star = isFav ? "★" : "☆";
    if (node.favBtn.textContent !== star) node.favBtn.textContent = star;

    let show = true;
    if (ACTIVE_CAT === "favorites") show = isFav;
    else if (ACTIVE_CAT !== "all") show = tool.cat === ACTIVE_CAT;
    if (show && q) {
      const hay = normalizeSearch(
        `${tool.title.tr} ${tool.title.en} ${tool.desc.tr} ${tool.desc.en} ${tool.keywords} ${badgeText}`
      );
      show = hay.includes(q);
    }

    node.el.classList.toggle("hidden", !show);
    if (show) {
      // Pin favorites first via CSS order (zero DOM node detaching!)
      node.el.style.order = (ACTIVE_CAT === "all" && !q && isFav) ? String(baseIdx - 1000) : String(baseIdx);
      if (animate) {
        node.el.classList.remove("animate-in");
        node.el.style.animationDelay = `${Math.min(visibleIds.length * 14, 150)}ms`;
      }
      visibleIds.push(tool.id);
    }
  });

  if (animate && visibleIds.length) {
    requestAnimationFrame(() => {
      visibleIds.forEach((id) => CARD_NODES.get(id)?.el.classList.add("animate-in"));
    });
  }

  const empty = $("#emptyState");
  if (visibleIds.length === 0) {
    empty.classList.remove("hidden");
    const isFavEmpty = ACTIVE_CAT === "favorites" && !q;
    $("#emptyTitle").textContent = isFavEmpty ? t.emptyFavTitle : t.emptyTitle;
    $("#emptyDesc").textContent = isFavEmpty ? t.emptyFavDesc : t.emptyDesc;
  } else {
    empty.classList.add("hidden");
  }
}

// Modal Workspace
function stopActiveMedia() {
  const media = $("#modalBody")?.querySelectorAll("video, audio") || [];
  media.forEach((m) => {
    try {
      m.pause();
      m.removeAttribute("src");
      m.load();
    } catch {}
  });
}

function openToolModal(tool, preserveFiles = null) {
  stopActiveMedia();
  CURRENT_TOOL = tool;
  SELECTED_FILES = preserveFiles ? [...preserveFiles] : [];

  const modal = $("#toolModal");
  modal.classList.toggle("modal-wide", !!tool.wide);

  $("#modalTitle").textContent = L(tool.title);
  $("#modalDesc").textContent = L(tool.desc);
  const iconEl = $("#modalIcon");
  iconEl.className = `card-icon cat-${tool.cat}`;
  iconEl.innerHTML = ICONS[tool.icon] || ICONS.shield;

  updateOutPathHint();
  $("#modalFooter").classList.toggle("hidden", !!tool.clientOnly);
  $("#runBtn .btn-text").textContent = tool.id === "password_gen" ? T().genPwd : T().run;

  if (tool.clientOnly && tool.id === "text_studio") {
    renderTextStudio();
  } else {
    renderStandardWorkspace(tool);
    if (SELECTED_FILES.length) {
      renderFileList(tool);
      if (tool.preview) renderPreviewForTool(SELECTED_FILES[0], tool);
    }
  }

  const backdrop = $("#modalBackdrop");
  backdrop.classList.add("open");
  backdrop.setAttribute("aria-hidden", "false");
}

function closeToolModal() {
  stopActiveMedia();
  RUN_SEQ++;
  const backdrop = $("#modalBackdrop");
  backdrop.classList.remove("open");
  backdrop.setAttribute("aria-hidden", "true");
  CURRENT_TOOL = null;
  SELECTED_FILES = [];
}

function renderStandardWorkspace(tool) {
  const body = $("#modalBody");
  const t = T();
  body.innerHTML = "";

  if (tool.needsFfmpeg && !FFMPEG_OK) {
    const warn = document.createElement("div");
    warn.className = "ffmpeg-banner";
    warn.style.marginBottom = "0";
    warn.innerHTML = `<div class="ffmpeg-banner-dot">!</div><div class="ffmpeg-banner-text">${escapeHtml(t.ffmpegMissing)}</div>`;
    body.appendChild(warn);
  }

  if (!tool.noFiles) {
    const dz = document.createElement("div");
    dz.className = "dropzone";
    dz.id = "dropzone";
    dz.innerHTML = `
      <div class="dropzone-icon">${ICONS.upload}</div>
      <div class="dropzone-title">${escapeHtml(tool.multiple ? t.dropMulti : t.dropSingle)}</div>
      <div class="dropzone-sub">${escapeHtml(t.dropSub)}</div>
      <input type="file" id="hiddenFileInput" class="hidden" ${tool.multiple ? "multiple" : ""} accept="${escapeHtml(tool.accept || "*/*")}" />
    `;
    body.appendChild(dz);

    const fileListWrap = document.createElement("div");
    fileListWrap.id = "fileListWrap";
    fileListWrap.className = "hidden";
    fileListWrap.innerHTML = `
      <div class="file-list-head">
        <span id="fileListSummary"></span>
        <button type="button" class="btn btn-ghost btn-sm" id="clearFilesBtn">${escapeHtml(t.clearAll)}</button>
      </div>
      <div class="file-list" id="fileList"></div>
    `;
    body.appendChild(fileListWrap);

    fileListWrap.querySelector("#clearFilesBtn").addEventListener("click", () => {
      SELECTED_FILES = [];
      stopActiveMedia();
      renderFileList(tool);
      const pw = $("#mediaPreviewWrap");
      if (pw) { pw.classList.add("hidden"); pw.innerHTML = ""; }
    });

    if (tool.preview) {
      const prev = document.createElement("div");
      prev.id = "mediaPreviewWrap";
      prev.className = "hidden";
      body.appendChild(prev);
    }

    setupDropzone(dz, body, tool);
  }

  if (tool.qrPresets) {
    const presets = document.createElement("div");
    presets.className = "qr-presets";
    presets.innerHTML = `
      <button type="button" class="btn btn-ghost btn-sm" data-qr="url">${escapeHtml(t.qrUrl)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-qr="wifi">${escapeHtml(t.qrWifi)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-qr="iban">${escapeHtml(t.qrIban)}</button>
    `;
    presets.querySelectorAll("[data-qr]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ta = body.querySelector('[data-opt="content"]');
        if (!ta) return;
        const kind = btn.dataset.qr;
        if (kind === "wifi") ta.value = "WIFI:T:WPA;S:MyNetwork;P:MyPassword;;";
        else if (kind === "url") ta.value = "https://example.com";
        else if (kind === "iban") ta.value = "TR00 0000 0000 0000 0000 0000 00";
        ta.focus();
      });
    });
    body.appendChild(presets);
  }

  if (tool.fields && tool.fields.length) {
    const grid = document.createElement("div");
    grid.className = "options-grid";
    grid.id = "optionsGrid";

    const checkboxes = tool.fields.filter((f) => f.type === "checkbox");
    const others = tool.fields.filter((f) => f.type !== "checkbox");

    others.forEach((f) => {
      const wrap = document.createElement("div");
      wrap.className = `field ${f.full ? "full" : ""}`;
      wrap.dataset.fieldWrap = f.name;
      const lbl = escapeHtml(L(f.label));
      const ph = escapeHtml(L(f.placeholder) || "");
      const defVal = L(f.value);

      let ctrl = "";
      if (f.type === "select") {
        const opts = f.options.map(([v, label]) =>
          `<option value="${escapeHtml(v)}" ${v === defVal ? "selected" : ""}>${escapeHtml(L(label))}</option>`
        ).join("");
        ctrl = `<select data-opt="${escapeHtml(f.name)}">${opts}</select>`;
      } else if (f.type === "textarea") {
        ctrl = `<textarea data-opt="${escapeHtml(f.name)}" placeholder="${ph}">${escapeHtml(defVal || "")}</textarea>`;
      } else {
        ctrl = `<input type="${escapeHtml(f.type)}" data-opt="${escapeHtml(f.name)}" value="${escapeHtml(defVal ?? "")}" placeholder="${ph}" ${f.min !== undefined ? `min="${f.min}"` : ""} ${f.max !== undefined ? `max="${f.max}"` : ""} ${f.step !== undefined ? `step="${f.step}"` : ""} />`;
      }
      wrap.innerHTML = `<label>${lbl}</label>${ctrl}`;
      grid.appendChild(wrap);
    });

    if (checkboxes.length) {
      const row = document.createElement("div");
      row.className = "field full checkbox-row";
      checkboxes.forEach((f) => {
        const lbl = document.createElement("label");
        lbl.className = "checkbox-item";
        lbl.innerHTML = `<input type="checkbox" data-opt="${escapeHtml(f.name)}" ${f.value ? "checked" : ""} /> <span>${escapeHtml(L(f.label))}</span>`;
        row.appendChild(lbl);
      });
      grid.appendChild(row);
    }
    body.appendChild(grid);

    // Conditional field visibility / disabling + live image crop overlay updates
    const evalCond = (cond, opts) => {
      const depVal = opts[cond.field];
      if ("eq" in cond) return depVal === cond.eq;
      if ("neq" in cond) return depVal !== cond.neq;
      if ("in" in cond) return cond.in.includes(depVal);
      return true;
    };

    const syncConditions = () => {
      const opts = collectOptions();
      tool.fields.forEach((f) => {
        const wrap = grid.querySelector(`[data-field-wrap="${f.name}"]`);
        if (!wrap) return;
        if (f.enableWhen) wrap.classList.toggle("is-disabled", !evalCond(f.enableWhen, opts));
        if (f.showWhen) wrap.classList.toggle("hidden", !evalCond(f.showWhen, opts));
      });
      if (tool.preview === "image_crop") updateCropOverlay();
    };

    grid.addEventListener("change", syncConditions);
    grid.addEventListener("input", () => {
      if (tool.preview === "image_crop") updateCropOverlay();
    });
    syncConditions();
  }

  const resArea = document.createElement("div");
  resArea.id = "resultArea";
  body.appendChild(resArea);
}

function setupDropzone(dz, _modalBody, tool) {
  const input = dz.querySelector("#hiddenFileInput");

  dz.addEventListener("click", async () => {
    if (!NATIVE_DIALOGS) {
      input.click();
      return;
    }
    if (PICKING_DIALOG) return;
    PICKING_DIALOG = true;
    try {
      const res = await apiPost("/api/dialog/files", {
        multiple: !!tool.multiple,
        filter: tool.filter || T().allFilesFilter,
        all_files_label: T().allFilesFilter,
      });
      if (!CURRENT_TOOL || CURRENT_TOOL.id !== tool.id) return;
      if (res.files?.length) addPickedFiles(res.files, tool);
    } catch {
      input.click();
    } finally {
      PICKING_DIALOG = false;
    }
  });

  input.addEventListener("change", async () => {
    if (input.files.length) await uploadDroppedFiles(Array.from(input.files), tool);
    input.value = "";
  });
}

function initModalDragAndDrop() {
  const modalBody = $("#modalBody");

  // Prevent browser/WebView2 from navigating to a dropped file if dropped outside modal
  window.addEventListener("dragover", (e) => e.preventDefault());
  window.addEventListener("drop", (e) => e.preventDefault());

  modalBody.addEventListener("dragover", (e) => {
    if (!CURRENT_TOOL || CURRENT_TOOL.noFiles) return;
    e.preventDefault();
    $("#dropzone")?.classList.add("dragover");
  });

  modalBody.addEventListener("dragleave", (e) => {
    if (!modalBody.contains(e.relatedTarget)) {
      $("#dropzone")?.classList.remove("dragover");
    }
  });

  modalBody.addEventListener("drop", async (e) => {
    if (!CURRENT_TOOL || CURRENT_TOOL.noFiles) return;
    e.preventDefault();
    $("#dropzone")?.classList.remove("dragover");
    const tool = CURRENT_TOOL;
    const dropped = Array.from(e.dataTransfer?.files || []);
    if (!dropped.length) return;

    const nativePaths = dropped.map((f) => f.pywebviewFullPath).filter(Boolean);
    if (nativePaths.length === dropped.length) {
      try {
        const res = await apiPost("/api/register", { paths: tool.multiple ? nativePaths : [nativePaths[0]] });
        if (!CURRENT_TOOL || CURRENT_TOOL.id !== tool.id) return;
        if (res.files?.length) {
          addPickedFiles(res.files, tool);
          return;
        }
      } catch {}
    }
    await uploadDroppedFiles(dropped, tool);
  });
}

async function uploadDroppedFiles(fileObjs, tool) {
  const list = tool.multiple ? fileObjs : [fileObjs[0]];
  const fd = new FormData();
  list.forEach((f) => fd.append("files", f));
  try {
    toast(T().preparingFile);
    const res = await fetch("/api/upload", {
      method: "POST",
      headers: { "X-LV-Token": TOKEN },
      body: fd,
    });
    const data = await res.json();
    if (!data.ok) throw new Error(data.error || T().uploadFailed);
    if (!CURRENT_TOOL || CURRENT_TOOL.id !== tool.id) return;
    addPickedFiles(data.files, tool);
  } catch (err) {
    toast(err.message, "error");
  }
}

function addPickedFiles(items, tool) {
  if (tool.multiple) {
    SELECTED_FILES = SELECTED_FILES.concat(items);
  } else {
    SELECTED_FILES = [items[0]];
  }
  renderFileList(tool);
  if (tool.preview && SELECTED_FILES.length) renderPreviewForTool(SELECTED_FILES[0], tool);
}

function renderFileList(tool) {
  const wrap = $("#fileListWrap");
  const list = $("#fileList");
  const dz = $("#dropzone");
  if (dz && tool.preview) dz.classList.toggle("compact", SELECTED_FILES.length > 0);
  if (!wrap || !list) return;

  if (!SELECTED_FILES.length) {
    wrap.classList.add("hidden");
    list.innerHTML = "";
    return;
  }

  wrap.classList.remove("hidden");
  const totalSz = SELECTED_FILES.reduce((acc, f) => acc + (f.size || 0), 0);
  $("#fileListSummary").textContent = T().selectedFiles(SELECTED_FILES.length, formatBytes(totalSz));
  $("#clearFilesBtn").classList.toggle("hidden", SELECTED_FILES.length < 2);

  list.innerHTML = "";
  SELECTED_FILES.forEach((f, idx) => {
    const metaTxt = formatMetaBadge(f.meta);
    const row = document.createElement("div");
    row.className = "file-item";
    row.innerHTML = `
      <div class="file-info">
        <span aria-hidden="true">📄</span>
        <span class="file-name" title="${escapeHtml(f.path)}">${escapeHtml(f.name)}</span>
        ${metaTxt ? `<span class="file-meta-pill">${escapeHtml(metaTxt)}</span>` : ""}
        <span class="file-size">${formatBytes(f.size)}</span>
      </div>
      <div class="file-actions">
        ${tool.reorder && idx > 0 ? `<button type="button" class="mini-btn" data-act="up" title="${escapeHtml(T().moveUp)}">↑</button>` : ""}
        ${tool.reorder && idx < SELECTED_FILES.length - 1 ? `<button type="button" class="mini-btn" data-act="down" title="${escapeHtml(T().moveDown)}">↓</button>` : ""}
        <button type="button" class="mini-btn del" data-act="del" title="${escapeHtml(T().remove)}">✕</button>
      </div>
    `;
    row.querySelectorAll(".mini-btn").forEach((b) => {
      b.addEventListener("click", () => {
        const act = b.dataset.act;
        if (act === "del") SELECTED_FILES.splice(idx, 1);
        else if (act === "up") [SELECTED_FILES[idx - 1], SELECTED_FILES[idx]] = [SELECTED_FILES[idx], SELECTED_FILES[idx - 1]];
        else if (act === "down") [SELECTED_FILES[idx + 1], SELECTED_FILES[idx]] = [SELECTED_FILES[idx], SELECTED_FILES[idx + 1]];
        renderFileList(tool);
        if (tool.preview) {
          if (SELECTED_FILES.length) renderPreviewForTool(SELECTED_FILES[0], tool);
          else {
            stopActiveMedia();
            const pw = $("#mediaPreviewWrap");
            if (pw) { pw.classList.add("hidden"); pw.innerHTML = ""; }
          }
        }
      });
    });
    list.appendChild(row);
  });
}

function renderPreviewForTool(file, tool) {
  const wrap = $("#mediaPreviewWrap");
  if (!wrap) return;
  const src = `/api/stream?path=${encodeURIComponent(file.path)}&token=${TOKEN}`;
  const t = T();

  if (tool.preview === "image_crop") {
    wrap.className = "image-crop-preview";
    wrap.innerHTML = `
      <div class="crop-stage" id="cropStage">
        <img id="cropImg" src="${src}" alt="Preview" />
        <div class="crop-overlay" id="cropOverlay"></div>
      </div>
    `;
    const img = wrap.querySelector("#cropImg");
    img.addEventListener("load", updateCropOverlay);
    return;
  }

  wrap.className = "media-preview";
  wrap.innerHTML = `
    ${tool.preview === "video" ? `<video id="mediaPlayer" controls src="${src}"></video>` : `<audio id="mediaPlayer" controls src="${src}"></audio>`}
    <div class="trim-bar">
      <span class="trim-hint">${escapeHtml(t.trimHint)}</span>
      <div style="display:flex;gap:8px">
        <button type="button" class="btn btn-ghost btn-sm" id="setStartBtn">${escapeHtml(t.setStart)}</button>
        <button type="button" class="btn btn-ghost btn-sm" id="setEndBtn">${escapeHtml(t.setEnd)}</button>
      </div>
    </div>
  `;
  const player = wrap.querySelector("#mediaPlayer");
  wrap.querySelector("#setStartBtn").addEventListener("click", () => {
    const inp = document.querySelector('#modalBody [data-opt="start"]');
    if (inp) inp.value = formatTimeSec(player.currentTime);
  });
  wrap.querySelector("#setEndBtn").addEventListener("click", () => {
    const inp = document.querySelector('#modalBody [data-opt="end"]');
    if (inp) inp.value = formatTimeSec(player.currentTime);
  });
}

function updateCropOverlay() {
  const img = $("#cropImg");
  const ov = $("#cropOverlay");
  if (!img || !ov || !img.naturalWidth) return;

  const opts = collectOptions();
  const w = img.clientWidth;
  const h = img.clientHeight;
  if (!w || !h) return;

  let left = 0, top = 0, cw = w, ch = h;
  if (opts.ratio === "custom") {
    const lp = Math.max(0, Math.min(90, parseFloat(opts.left_pct) || 0)) / 100;
    const rp = Math.max(0, Math.min(90, parseFloat(opts.right_pct) || 0)) / 100;
    const tp = Math.max(0, Math.min(90, parseFloat(opts.top_pct) || 0)) / 100;
    const bp = Math.max(0, Math.min(90, parseFloat(opts.bottom_pct) || 0)) / 100;
    left = w * lp;
    top = h * tp;
    cw = Math.max(8, w * (1 - lp - rp));
    ch = Math.max(8, h * (1 - tp - bp));
  } else {
    const ratios = { "1:1": 1, "16:9": 16 / 9, "4:3": 4 / 3, "3:2": 3 / 2, "4:5": 4 / 5, "9:16": 9 / 16 };
    const target = ratios[opts.ratio] || 1;
    const cur = w / h;
    if (cur > target) {
      cw = h * target;
      ch = h;
    } else {
      cw = w;
      ch = w / target;
    }
    const anchor = opts.anchor || "center";
    if (anchor === "top") { left = (w - cw) / 2; top = 0; }
    else if (anchor === "bottom") { left = (w - cw) / 2; top = h - ch; }
    else if (anchor === "left") { left = 0; top = (h - ch) / 2; }
    else if (anchor === "right") { left = w - cw; top = (h - ch) / 2; }
    else { left = (w - cw) / 2; top = (h - ch) / 2; }
  }

  ov.style.left = `${left}px`;
  ov.style.top = `${top}px`;
  ov.style.width = `${cw}px`;
  ov.style.height = `${ch}px`;
}

function collectOptions() {
  const opts = {};
  document.querySelectorAll("#modalBody [data-opt]").forEach((el) => {
    const key = el.dataset.opt;
    opts[key] = el.type === "checkbox" ? el.checked : el.value;
  });
  return opts;
}

async function runCurrentTool() {
  if (!CURRENT_TOOL) return;
  const toolId = CURRENT_TOOL.id;
  const mySeq = ++RUN_SEQ;

  const btn = $("#runBtn");
  const spinner = btn.querySelector(".spinner");
  const textEl = btn.querySelector(".btn-text");
  const origText = toolId === "password_gen" ? T().genPwd : T().run;

  btn.disabled = true;
  spinner.classList.remove("hidden");
  textEl.textContent = T().running;

  try {
    const res = await apiPost(`/api/run/${toolId}`, {
      files: SELECTED_FILES.map((f) => f.path),
      options: collectOptions(),
      output_dir: OUTPUT_DIR,
      lang: LANG,
    });
    if (mySeq !== RUN_SEQ || !CURRENT_TOOL || CURRENT_TOOL.id !== toolId) return;
    renderResult(res);
    toast(res.message || T().doneToast, "success");
  } catch (err) {
    if (mySeq === RUN_SEQ) toast(err.message, "error");
  } finally {
    if (mySeq === RUN_SEQ) {
      btn.disabled = false;
      spinner.classList.add("hidden");
      textEl.textContent = origText;
    }
  }
}

function renderResult(res) {
  const area = $("#resultArea");
  if (!area) return;
  const t = T();
  area.innerHTML = "";

  const card = document.createElement("div");
  card.className = "result-card";

  let sizeHtml = "";
  if (res.stats && res.stats.before_size > 0 && res.stats.after_size > 0) {
    const diff = res.stats.before_size - res.stats.after_size;
    const pct = Math.round((diff / res.stats.before_size) * 100);
    const pctText = pct > 0 ? t.sizeReduced(pct) : "";
    sizeHtml = `<span class="size-badge">${formatBytes(res.stats.before_size)} → ${formatBytes(res.stats.after_size)}${escapeHtml(pctText)}</span>`;
  }

  card.innerHTML = `
    <div class="result-head">
      <div class="result-msg">✓ ${escapeHtml(res.message)}</div>
      ${sizeHtml}
    </div>
  `;

  const d = res.data || {};
  if (d.qr_base64) {
    const qrDiv = document.createElement("div");
    qrDiv.className = "qr-preview";
    const img = document.createElement("img");
    img.src = d.qr_base64;
    img.alt = "QR Code";
    qrDiv.appendChild(img);
    card.appendChild(qrDiv);
  }

  if (d.password) {
    const pwdBox = document.createElement("div");
    pwdBox.className = "pwd-display";
    const pwdSpan = document.createElement("span");
    pwdSpan.id = "genPwdVal";
    // Use textContent so < and > characters in passwords NEVER get parsed as HTML tags!
    pwdSpan.textContent = d.password;
    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "btn btn-primary btn-sm";
    copyBtn.textContent = t.copy;
    copyBtn.addEventListener("click", async () => {
      await copyText(d.password);
      toast(T().copied, "success");
    });
    pwdBox.appendChild(pwdSpan);
    pwdBox.appendChild(copyBtn);
    card.appendChild(pwdBox);

    const ent = document.createElement("div");
    ent.style.cssText = "font-size:12px;color:var(--text-muted)";
    ent.innerHTML = `${escapeHtml(t.entropy)} <strong>${escapeHtml(d.entropy)} bit</strong>`;
    card.appendChild(ent);
  }

  if (d.text !== undefined) {
    const box = document.createElement("div");
    box.className = "code-box";
    box.textContent = d.text;
    card.appendChild(box);

    const row = document.createElement("div");
    const cbtn = document.createElement("button");
    cbtn.type = "button";
    cbtn.className = "btn btn-ghost btn-sm";
    cbtn.textContent = t.copyText;
    cbtn.addEventListener("click", async () => {
      await copyText(d.text);
      toast(T().copied, "success");
    });
    row.appendChild(cbtn);
    card.appendChild(row);
  }

  if (d.hashes) {
    if (d.match === true || d.match === false) {
      const mEl = document.createElement("div");
      mEl.style.cssText = `font-weight:700;font-size:13px;color:${d.match ? "var(--success-text)" : "var(--danger-text)"}`;
      mEl.textContent = d.match ? t.hashMatchOk : t.hashMatchFail;
      card.appendChild(mEl);
    }
    const hList = document.createElement("div");
    hList.className = "hash-list";
    [["MD5", d.hashes.md5], ["SHA1", d.hashes.sha1], ["SHA256", d.hashes.sha256], ["SHA512", d.hashes.sha512]].forEach(([algo, val]) => {
      const row = document.createElement("div");
      row.className = "hash-row";
      row.innerHTML = `
        <span class="hash-algo">${algo}</span>
        <span class="hash-val" title="${escapeHtml(val)}">${escapeHtml(val)}</span>
        <button type="button" class="btn btn-ghost btn-sm">${escapeHtml(t.copy)}</button>
      `;
      row.querySelector("button").addEventListener("click", async () => {
        await copyText(val);
        toast(`${algo} — ${T().copied}`, "success");
      });
      hList.appendChild(row);
    });
    card.appendChild(hList);
  }

  if (d.exif_report) {
    const box = document.createElement("div");
    box.className = "code-box";
    box.textContent = d.exif_report.map((r) =>
      t.exifCleared(r.file, r.removed_count) + (r.tags.length ? `\n   ${r.tags.join(" | ")}` : "")
    ).join("\n");
    card.appendChild(box);
  }

  if (res.output_files && res.output_files.length) {
    if (res.output_files.length > 1) {
      const list = document.createElement("div");
      list.className = "output-files-list";
      const shown = res.output_files.slice(0, 8);
      list.textContent = shown.map((p) => p.split(/[\\/]/).pop()).join("\n") +
        (res.output_files.length > 8 ? `\n${t.moreFiles(res.output_files.length - 8)}` : "");
      card.appendChild(list);
    }

    const first = res.output_files[0];
    const actRow = document.createElement("div");
    actRow.className = "result-actions";
    actRow.innerHTML = `
      <button type="button" class="btn btn-primary btn-sm" id="revealBtn">${escapeHtml(t.showInFolder)}</button>
      ${res.output_files.length === 1 ? `<button type="button" class="btn btn-ghost btn-sm" id="openFileBtn">${escapeHtml(t.openFile)}</button>` : ""}
    `;
    actRow.querySelector("#revealBtn").addEventListener("click", () => revealPath(first));
    actRow.querySelector("#openFileBtn")?.addEventListener("click", () => openFile(first));
    card.appendChild(actRow);
  }

  area.appendChild(card);
  card.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// Offline Text / JSON / Base64 / UUID / Timestamp Studio
function renderTextStudio() {
  const body = $("#modalBody");
  const s = T().studio;
  body.innerHTML = `
    <div class="studio-actions">
      <button type="button" class="btn btn-primary btn-sm" data-ts="json_pretty">${escapeHtml(s.jsonPretty)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-ts="json_min">${escapeHtml(s.jsonMin)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-ts="b64_enc">${escapeHtml(s.b64Enc)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-ts="b64_dec">${escapeHtml(s.b64Dec)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-ts="url_enc">${escapeHtml(s.urlEnc)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-ts="url_dec">${escapeHtml(s.urlDec)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-ts="upper">${escapeHtml(s.upper)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-ts="lower">${escapeHtml(s.lower)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-ts="sort_dedupe">${escapeHtml(s.sortDedupe)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-ts="uuid">${escapeHtml(s.uuid)}</button>
      <button type="button" class="btn btn-ghost btn-sm" data-ts="timestamp">${escapeHtml(s.timestamp)}</button>
    </div>
    <div class="studio-panes">
      <div class="field">
        <label style="display:flex;justify-content:space-between;gap:8px">
          <span>${escapeHtml(s.inputLabel)}</span>
          <span id="tsStats" style="font-weight:400;color:var(--text-dim)">${escapeHtml(s.stats(0, 0, 0))}</span>
        </label>
        <textarea id="tsInput" placeholder="${escapeHtml(s.inputPlaceholder)}"></textarea>
      </div>
      <div class="field">
        <label>${escapeHtml(s.outputLabel)}</label>
        <textarea id="tsOutput" readonly placeholder="${escapeHtml(s.outputPlaceholder)}"></textarea>
      </div>
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:8px">
      <button type="button" class="btn btn-primary btn-sm" id="tsCopy">${escapeHtml(s.copyOut)}</button>
      <button type="button" class="btn btn-ghost btn-sm" id="tsSwap">${escapeHtml(s.swap)}</button>
      <button type="button" class="btn btn-ghost btn-sm" id="tsClear">${escapeHtml(s.clear)}</button>
    </div>
  `;

  const inp = $("#tsInput");
  const out = $("#tsOutput");
  const updateStats = () => {
    const v = inp.value;
    const words = v.trim() ? v.trim().split(/\s+/).length : 0;
    const lines = v ? v.split(/\r?\n/).length : 0;
    $("#tsStats").textContent = T().studio.stats(v.length, words, lines);
  };
  inp.addEventListener("input", updateStats);

  body.querySelectorAll("[data-ts]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const v = inp.value;
      const locale = LANG === "tr" ? "tr-TR" : "en-US";
      try {
        switch (btn.dataset.ts) {
          case "json_pretty": out.value = JSON.stringify(JSON.parse(v), null, 2); break;
          case "json_min": out.value = JSON.stringify(JSON.parse(v)); break;
          case "b64_enc": out.value = utf8ToBase64(v); break;
          case "b64_dec": out.value = base64ToUtf8(v); break;
          case "url_enc": out.value = encodeURIComponent(v); break;
          case "url_dec": out.value = decodeURIComponent(v); break;
          case "upper": out.value = v.toLocaleUpperCase(locale); break;
          case "lower": out.value = v.toLocaleLowerCase(locale); break;
          case "sort_dedupe": {
            const lines = v.split(/\r?\n/).map((x) => x.trimEnd()).filter((x) => x.length > 0);
            out.value = [...new Set(lines)].sort((a, b) => a.localeCompare(b, locale)).join("\n");
            break;
          }
          case "uuid": {
            const id = crypto.randomUUID ? crypto.randomUUID() : "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
              const r = (Math.random() * 16) | 0;
              return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
            });
            out.value = id;
            break;
          }
          case "timestamp": {
            const trimmed = v.trim();
            if (!trimmed) {
              const now = new Date();
              out.value = `Unix (s):  ${Math.floor(now.getTime() / 1000)}\nUnix (ms): ${now.getTime()}\nISO 8601:  ${now.toISOString()}\nLocal:     ${now.toLocaleString(locale)}`;
            } else if (/^\d{9,13}$/.test(trimmed)) {
              const ms = trimmed.length <= 10 ? Number(trimmed) * 1000 : Number(trimmed);
              const d = new Date(ms);
              out.value = `ISO 8601: ${d.toISOString()}\nLocal:    ${d.toLocaleString(locale)}`;
            } else {
              const parsed = Date.parse(trimmed);
              if (Number.isNaN(parsed)) throw new Error("Invalid date/timestamp");
              out.value = `Unix (s):  ${Math.floor(parsed / 1000)}\nUnix (ms): ${parsed}\nISO 8601:  ${new Date(parsed).toISOString()}`;
            }
            break;
          }
        }
      } catch (e) {
        toast(T().studio.errPrefix + e.message, "error");
      }
    });
  });

  $("#tsCopy").addEventListener("click", async () => {
    if (!out.value) return;
    await copyText(out.value);
    toast(T().copied, "success");
  });

  $("#tsSwap").addEventListener("click", () => {
    if (!out.value) return;
    inp.value = out.value;
    out.value = "";
    updateStats();
  });

  $("#tsClear").addEventListener("click", () => {
    inp.value = "";
    out.value = "";
    updateStats();
  });
}

async function checkSystemCapabilities() {
  try {
    const res = await fetch("/api/system", { headers: { "X-LV-Token": TOKEN } });
    if (!res.ok) return;
    const data = await res.json();
    FFMPEG_OK = !!data.ffmpeg;
    NATIVE_DIALOGS = !!data.native_dialogs;
    $("#ffmpegBanner").classList.toggle("hidden", FFMPEG_OK);
    // Sync native Windows titlebar once window HWND is ready
    const theme = document.documentElement.getAttribute("data-theme") || "dark";
    apiPost("/api/window/theme", { theme }).catch(() => {});
  } catch {}
}

// Init & Event Wiring
document.addEventListener("DOMContentLoaded", () => {
  const savedTheme = localStorage.getItem("lv_theme") || "dark";
  document.documentElement.setAttribute("data-theme", savedTheme);
  updateThemeIcon(savedTheme, false);

  $("#themeBtn").addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("lv_theme", next);
    updateThemeIcon(next);
  });

  $("#langBtn").addEventListener("click", toggleLanguage);
  $("#outputDirBtn").addEventListener("click", pickOutputFolder);
  $("#outPathHint").addEventListener("click", pickOutputFolder);

  $("#categoryBar").addEventListener("click", (e) => {
    const pill = e.target.closest(".cat-pill");
    if (!pill) return;
    document.querySelectorAll(".cat-pill").forEach((p) => p.classList.remove("active"));
    pill.classList.add("active");
    ACTIVE_CAT = pill.dataset.cat;
    renderGrid(true);
  });

  const searchInput = $("#searchInput");
  const searchClear = $("#searchClearBtn");
  const syncSearchClear = () => searchClear.classList.toggle("hidden", !searchInput.value);

  searchInput.addEventListener("input", (e) => {
    SEARCH_Q = e.target.value;
    syncSearchClear();
    renderGrid(false);
  });

  searchClear.addEventListener("click", () => {
    SEARCH_Q = "";
    searchInput.value = "";
    syncSearchClear();
    renderGrid(false);
    searchInput.focus();
  });

  const resetHome = () => {
    SEARCH_Q = "";
    searchInput.value = "";
    syncSearchClear();
    ACTIVE_CAT = "all";
    document.querySelectorAll(".cat-pill").forEach((p) => p.classList.toggle("active", p.dataset.cat === "all"));
    renderGrid(true);
  };
  $("#brandHome").addEventListener("click", resetHome);
  $("#brandHome").addEventListener("keydown", (e) => { if (e.key === "Enter") resetHome(); });

  $("#closeModalBtn").addEventListener("click", closeToolModal);
  $("#cancelBtn").addEventListener("click", closeToolModal);
  $("#modalBackdrop").addEventListener("click", (e) => {
    if (e.target.id === "modalBackdrop") closeToolModal();
  });
  $("#runBtn").addEventListener("click", runCurrentTool);
  initModalDragAndDrop();

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      searchInput.focus();
      searchInput.select();
    } else if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && CURRENT_TOOL && !CURRENT_TOOL.clientOnly) {
      e.preventDefault();
      if (!$("#runBtn").disabled) runCurrentTool();
    } else if (e.key === "Escape") {
      if (CURRENT_TOOL) closeToolModal();
      else if (SEARCH_Q) {
        SEARCH_Q = "";
        searchInput.value = "";
        syncSearchClear();
        renderGrid(false);
      }
    }
  });

  applyLanguageUI();
  renderGrid(true);
  checkSystemCapabilities();
});
