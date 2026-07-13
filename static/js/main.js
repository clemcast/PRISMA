// ==========================================
// 1. CONFIGURACIÓN GLOBAL Y VARIABLES
// ==========================================
const html = document.documentElement;
const iconSpan = document.getElementById("seasonIcon");
const greetingP = document.getElementById("seasonGreeting");

// ==========================================
// 2. LÓGICA DE TEMPORADAS (AUTOMÁTICA)
// ==========================================
function setSeason(seasonCode) {
    // Limpiamos atributos anteriores
    html.removeAttribute("data-season");
    if (iconSpan) iconSpan.textContent = "";
    if (greetingP) greetingP.textContent = "";
    
    if (seasonCode === 'none') return;
    
    const assets = {
        'navidad': { icon: "🎄", msg: "❄️ ¡Felices Fiestas! Gracias por tu esfuerzo este año." },
        'muertos': { icon: "💀", msg: "🕯️ Recordando a los que nos inspiran." },
        'rosa':    { icon: "🎀", msg: "💗 Octubre Rosa: La prevención salva vidas." },
        'patrio':  { icon: "🇲🇽", msg: "¡Viva México! Calidad y orgullo." },
        'ingeniero': { icon: "👷", msg: "1 de Julio: ¡Feliz Día del Ingeniero!" },
        'madres':  { icon: "💐", msg: "Reconociendo el esfuerzo diario. ¡Felicidades!" },
        'primavera': { icon: "🌻", msg: "Tiempos de renovación y crecimiento." },
        'sanvalentin': { icon: "❤️", msg: "La pasión por la excelencia nos une." }
    };

    if (assets[seasonCode]) {
        html.setAttribute("data-season", seasonCode);
        if (iconSpan) iconSpan.textContent = assets[seasonCode].icon;
        if (greetingP) greetingP.textContent = assets[seasonCode].msg;
    }
}

function checkAutoSeason() {
    const today = new Date(); 
    const m = today.getMonth() + 1; 
    const d = today.getDate();
    let s = 'none';

    // Reglas de calendario
    if (m === 12 || (m === 1 && d <= 6)) s = 'navidad';
    else if ((m === 10 && d >= 25) || (m === 11 && d <= 2)) s = 'muertos';
    else if (m === 10) s = 'rosa';
    else if (m === 9) s = 'patrio';
    else if (m === 7 && d === 1) s = 'ingeniero';
    else if (m === 5 && d <= 10) s = 'madres';
    else if (m === 3 && d >= 21) s = 'primavera';
    else if (m === 2 && d <= 14) s = 'sanvalentin';
    
    setSeason(s);
}

// Ejecutar chequeo de temporada al iniciar
checkAutoSeason();

// ==========================================
// 3. LÓGICA DE MODO OSCURO (DARK MODE)
// ==========================================
const toggleBtn = document.getElementById('themeToggle');
const themeIcon = document.getElementById('themeIcon');

if (toggleBtn && themeIcon) {
    toggleBtn.addEventListener('click', () => {
        const current = html.getAttribute('data-bs-theme');
        const next = current === 'light' ? 'dark' : 'light';
        html.setAttribute('data-bs-theme', next);
        themeIcon.textContent = next === 'dark' ? '☀️' : '🌙';
    });
}

// ==========================================
// 4. LÓGICA DE BÚSQUEDA Y FILTROS
// ==========================================
let currentPage = 1;
let filterMap = {}; 

async function loadFilters() {
  try {
    const resp = await fetch("/filters"); 
    filterMap = await resp.json();
    
    const fS = document.getElementById("factory"); 
    fS.innerHTML = '<option value="">Todas las Fábricas</option>'; 
    
    // Ahora filterMap tiene nombres reales como llaves: {"Tenaris": [...], "Siderca": [...]}
    Object.keys(filterMap).sort().forEach(factoryName => {
        fS.add(new Option(factoryName, factoryName));
    });
  } catch(e){ console.error("Error cargando filtros:", e); }
}

// Evento: Cambio de Fábrica -> Actualizar Áreas
const factorySelect = document.getElementById("factory");
if (factorySelect) {
    factorySelect.addEventListener("change", function() {
        const selectedFactory = this.value;
        const aS = document.getElementById("area");
        aS.innerHTML = '<option value="">Todas las Áreas</option>';

        if (selectedFactory && filterMap[selectedFactory]) {
            filterMap[selectedFactory].forEach(areaName => {
                aS.add(new Option(areaName, areaName));
            });
            aS.disabled = false;
        } else {
            aS.disabled = true;
        }
    });
}

// ==========================================
// 5. RENDERIZADO DE RESULTADOS
// ==========================================
function renderResults(rows) {
  const c = document.getElementById("resultsContainer"); 
  c.innerHTML = "";
  
  if (!rows || !rows.length) { 
    c.innerHTML='<div class="alert alert-warning text-center">No se encontraron soluciones similares con los filtros actuales.</div>'; 
    return; 
  }

  rows.forEach((r, index) => {
    // Usamos 'confidence' que calcula el backend (backend devuelve 0 a 100)
    const scorePct = r.confidence ? r.confidence.toFixed(1) : (r.similarity * 100).toFixed(1); 
    
    const d = document.createElement("div"); 
    d.className="result-card";
    
    // Convertimos saltos de línea del SQL en <br> para visualización HTML
    const safeSolution = r.solution ? r.solution.replace(/\n/g, '<br>') : "Sin solución registrada.";

    d.innerHTML = `
      <div class="d-flex justify-content-between mb-2">
        <span class="badge bg-primary">Confianza: ${scorePct}%</span> 
        <span class="text-muted small">ID: ${r.id}</span>
      </div>
      
      <h6 class="fw-bold" style="color:var(--text-main)">${r.problem}</h6>
      
      <div class="solution-box">
        <div class="fw-bold text-success mb-1">Solución Registrada:</div>
        <div class="text-break">${safeSolution}</div>
      </div>
      
      <div class="d-flex justify-content-between align-items-center mt-3 pt-2 border-top">
          <div class="text-muted small">
            🏭 <strong>${r.factory}</strong> &bull; 📍 ${r.area}
            <br>📅 ${r.date || 'Fecha N/A'}
          </div>
          
          <div class="feedback-container text-end" id="fb-container-${r.id}">
             <small class="text-muted me-2">¿Fue útil?</small>
             <button class="feedback-btn text-success" title="Sí, funcionó" 
                     onclick="sendFeedback(this, '${r.id}', 1)">
                👍
             </button>
             <button class="feedback-btn text-secondary" title="No es relevante" 
                     onclick="sendFeedback(this, '${r.id}', 0)">
                👎
             </button>
          </div>
      </div>
    `;
    c.appendChild(d);
  });
}

// ==========================================
// 6. ENVÍO DE FEEDBACK (SQL)
// ==========================================
async function sendFeedback(btn, resultId, score) {
    const parentDiv = btn.parentElement;
    const queryText = document.getElementById("query").value;

    // Efecto visual inmediato (UX) - Reemplaza botones con mensaje
    parentDiv.innerHTML = score === 1 
        ? '<span class="badge bg-success">✅ ¡Gracias por confirmar!</span>'
        : '<span class="badge bg-secondary">Gracias por el reporte.</span>';

    try {
        await fetch("/feedback", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                query: queryText,      
                result_id: resultId,
                score: score, // 1 = Útil, 0 = No útil
                comment: "Feedback web"
            })
        });
        console.log(`Feedback enviado: ID ${resultId}, Score ${score}`);
    } catch (e) { 
        console.error("Error enviando feedback", e); 
        // Opcional: Podríamos mostrar un toast de error aquí
    }
}

// ==========================================
// 7. EJECUCIÓN DE BÚSQUEDA
// ==========================================
async function doSearch(p = 1) {
    const q = document.getElementById("query").value;
    const f = document.getElementById("factory").value;
    const a = document.getElementById("area").value;

    if (!q.trim()) return alert("Por favor escribe una descripción del problema.");

    document.getElementById("loader").style.display = "block";
    document.getElementById("resultsContainer").style.opacity = "0.5";
    
    // Limpiamos la IA si es nueva búsqueda (página 1)
    if (p === 1) {
        document.getElementById("ai-response-card").style.display = "none";
        document.getElementById("ai-content").innerHTML = "";
    }

    try {
        currentPage = p;
        const res = await fetch("/search", {
            method: "POST",
            headers: { 'Content-Type': 'application/json' }, // Header importante
            body: JSON.stringify({
                query: q,
                filters: { factory: f, area: a },
                page: p,
                page_size: 10
            })
        });

        if (!res.ok) throw new Error("Error en servidor");
        const dat = await res.json();

        // A. Mostrar Respuesta IA (Solo si existe y es página 1)
        const aiCard = document.getElementById("ai-response-card");
        if (p === 1 && dat.ai_answer) {
            // Formateo simple de saltos de línea para el HTML
            document.getElementById("ai-content").innerHTML = dat.ai_answer.replace(/\n/g, '<br>');
            aiCard.style.display = "block";
        }

        // B. Renderizar Resultados
        renderResults(dat.results);
        document.getElementById("count").innerText = dat.total_results || 0;

        // C. Paginación
        const pager = document.getElementById("pagerControls");
        const btnPrev = document.getElementById("prevBtn");
        const btnNext = document.getElementById("nextBtn");

        if (dat.total_results > 10) {
            pager.style.setProperty("display", "flex", "important");
            btnPrev.disabled = (p === 1);
            const totalPages = Math.ceil(dat.total_results / 10);
            btnNext.disabled = (p >= totalPages);
        } else {
            pager.style.setProperty("display", "none", "important");
        }

    } catch (err) {
        console.error(err);
        alert("Error al buscar: " + err.message);
    } finally {
        document.getElementById("loader").style.display = "none";
        document.getElementById("resultsContainer").style.opacity = "1";
    }
}

// Listeners de Interfaz
document.getElementById("prevBtn").addEventListener("click", (e) => { e.preventDefault(); if (currentPage > 1) doSearch(currentPage - 1); });
document.getElementById("nextBtn").addEventListener("click", (e) => { e.preventDefault(); doSearch(currentPage + 1); });
document.getElementById("searchForm").onsubmit = (e) => { e.preventDefault(); doSearch(1); };

// Iniciar carga de filtros al abrir
loadFilters();