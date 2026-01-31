# survey/widgets/week_calendar.py
from __future__ import annotations

from nicegui import ui
from typing import Any, List, Dict
import json

# Use the Photon assets/bootloader you shared
from survey.widgets.photon_autocomplete import _ensure_photon_assets as _ensure_photon

_CAL_ASSETS_READY = False


def ensure_calendar_assets() -> None:
    """Load Toast UI Calendar CSS and page styles once; also ensure Photon assets."""
    global _CAL_ASSETS_READY
    if _CAL_ASSETS_READY:
        return

    _ensure_photon()  # makes window._photonBoot available and injects styles

    ui.add_head_html(
        """
<link rel="stylesheet" href="https://uicdn.toast.com/calendar/v2.1.3/toastui-calendar.min.css">
<style>
  html, body, #app { height: 100%; }
  :root { --cal-h: 60vh; } /* calendar height */
  #cal { width: min(1100px, 96vw); height: var(--cal-h); margin: 12px auto; }

  dialog.wk-modal {
    width: min(800px, 96vw);
    max-width: 96vw;
    max-height: 90vh;
    overflow: auto;
    border: none; border-radius: 12px; padding: 20px;
    box-shadow: 0 12px 30px rgba(0,0,0,.2);
  }
  dialog::backdrop { background: rgba(0,0,0,.35); }
  .wk-row { margin: .5rem 0; }
  .wk-row label { display:block; font-size:.9rem; margin-bottom:.25rem; color:#374151; }
  .wk-row input { width:100%; padding:.5rem; border:1px solid #e5e7eb; border-radius:.5rem; }
  .wk-actions { display:flex; gap:.5rem; justify-content:flex-end; margin-top: .75rem; }
  .wk-actions button { padding:.5rem .8rem; border-radius:.5rem; border:1px solid #e5e7eb; background:#fff; cursor:pointer; }
  .wk-actions .primary { background:#2563eb; border-color:#2563eb; color:#fff; }
  .wk-actions .danger  { background:#ef4444; border-color:#ef4444; color:#fff; }
  .wk-muted { color:#6b7280; font-size:.9rem; }

  .toastui-calendar-day-name__date { display: none !important; } /* hide day numbers */

  /* Autocomplete container */
  .autocomplete-container { position: relative; width: 100%; max-width: 100%; min-width: 100%; }
  /* Ensure Photon input stretches full width (the Photon CSS is already injected globally) */
  .photon-ac-input { width: 100%; }

  .wk-recent { display:flex; flex-wrap:wrap; gap:.35rem; margin-top:.35rem; }
  .wk-recent .chip {
    border:1px solid #e5e7eb; border-radius:999px; padding:.25rem .6rem; cursor:pointer; background:#fff; font-size:.85rem;
  }

  /* Inline error under the location picker */
  .wk-error { color:#dc2626; font-size:.875rem; margin-top:.25rem; }
</style>
""",
        shared=True,
    )
    _CAL_ASSETS_READY = True


class WeekCalendar:
    """
    Renders:
      - calendar container <div id=container_id>
      - an edit dialog with a Photon autocomplete
      - the JS that boots Toast UI Calendar and exposes helper functions

    Public Python APIs:
      - await collect() -> List[Dict]
      - await push(url="/api/save-schedule")
      - await open_dialog(start_iso, end_iso, title='', location='')
    """

    def __init__(
        self,
        *,
        container_id: str = "cal",
        dialog_id: str = "wk_dialog",
        show_helper_label: bool = True,
        # With Photon, city is sometimes absent → require street + postcode + country
        require_complete: bool = True,
        allow_manual_fallback: bool = True,
        error_text: str = (
            "Please select a postal address (street, postal code, country), "
            "or type a description below."
        ),
        photon_url: str = "/api/photon",  # <— fastapi proxy for Photon
        lang: str = "en",
        limit: int = 7,
        debug: bool = False,
    ) -> None:
        ensure_calendar_assets()

        if show_helper_label:
            ui.label(
                "Tell us what your typical week looks like. "
                "Fill the calendar with locations you usually spend time (e.g., home, office, gym). "
                "Drag to create blocks, resize to adjust, and click to edit details."
            ).classes("text-sm text-gray-500 pl-2")
            ui.label(
                "The addresses you provide will not be saved in our database. "
                "They will only be used temporarily for generating personalized hazard information on secure university infrastructure."
            ).style("color: #2563EB;").classes("text-sm pl-2")

        # Calendar container
        ui.html(f'<div id="{container_id}"></div>')

        # Dialog markup
        ui.add_body_html(
            f"""
<dialog id="{dialog_id}" class="wk-modal">
  <h3 id="wk_title_text" style="margin:0 0 .5rem">Add block</h3>
  <div class="wk-row">
    <label for="wk_title">Title</label>
    <input id="wk_title" placeholder="Work, Home, Sports…" />
  </div>

  <div class="wk-row">
    <label>Location</label>
    <div id="wk_geo" class="autocomplete-container"></div>
    <div>Search in the box above or <b>choose from the following recent locations</b>:</div>
    <div id="wk_recent" class="wk-recent"></div>
    <div id="wk_loc_error" class="wk-error" style="display:none;"></div>
    <input id="wk_location_fallback" placeholder="(Optional) type a free-form location" style="display:none;" />
  </div>

  <div class="wk-row wk-muted" id="wk_time"></div>
  <div class="wk-actions">
    <button id="wk_cancel">Cancel</button>
    <button id="wk_delete" class="danger" style="display:none">Delete</button>
    <button id="wk_save" class="primary">Save</button>
  </div>
</dialog>
"""
        )

        # Main JS
        ui.add_body_html(
            f"""
<script>
(function(cfg){{
  const containerId = cfg.containerId;   // "{container_id}"
  const dialogId    = cfg.dialogId;      // "{dialog_id}"
  const apiName     = "weekCal_" + containerId;

  if (window[apiName]) return; // idempotent

  // === Photon config ===
  const PHOTON_URL = {json.dumps(photon_url)};
  const PHOTON_LANG = {json.dumps(lang)};
  const PHOTON_LIMIT = {json.dumps(limit)};
  const PHOTON_DEBUG = {json.dumps(debug)};

  // Validation settings:
  const requireComplete     = {json.dumps(require_complete)};
  const allowManualFallback = {json.dumps(allow_manual_fallback)};
  const errorText           = {json.dumps(error_text)};

  const CDN_PRIMARY = 'https://uicdn.toast.com/calendar/v2.1.3/toastui-calendar.min.js';
  const CDN_FALLBACK = 'https://cdn.jsdelivr.net/npm/@toast-ui/calendar@2.1.3/dist/toastui-calendar.min.js';

  function loadScript(src){{return new Promise((res,rej)=>{{const s=document.createElement('script');s.src=src;s.onload=res;s.onerror=()=>rej(new Error('load '+src));document.head.appendChild(s);}});}}
  async function ensureCalendar(){{ if (window.tui && window.tui.Calendar) return; try {{ await loadScript(CDN_PRIMARY); }} catch(_) {{ await loadScript(CDN_FALLBACK); }} await Promise.resolve(); }}

  function waitForEl(selector, timeoutMs = 10000) {{
    return new Promise((resolve, reject) => {{
      const start = Date.now();
      const t = setInterval(() => {{
        const el = document.querySelector(selector);
        if (el) {{ clearInterval(t); resolve(el); }}
        else if (Date.now() - start > timeoutMs) {{ clearInterval(t); reject(new Error('not found: ' + selector)); }}
      }}, 50);
    }});
  }}

  function toLocal(dt){{ return new Date(dt).toLocaleString([], {{weekday:'short', hour:'2-digit', minute:'2-digit'}}); }}
  function colorFor(title=''){{ const t=title.toLowerCase();
    if (t.includes('work')) return {{ backgroundColor:'#2563eb', borderColor:'#2563eb', color:'#fff' }};
    if (t.includes('home')) return {{ backgroundColor:'#16a34a', borderColor:'#16a34a', color:'#fff' }};
    if (t.includes('sport')||t.includes('gym')) return {{ backgroundColor:'#f59e0b', borderColor:'#f59e0b', color:'#000' }};
    if (t.includes('study')||t.includes('school')) return {{ backgroundColor:'#9333ea', borderColor:'#9333ea', color:'#fff' }};
    if (t.includes('sleep')) return {{ backgroundColor:'#0ea5e9', borderColor:'#0ea5e9', color:'#fff' }};
    return {{}};
  }}

  // --- In-memory event store
  const store = (function(existing){{
    if (existing && existing._ok) return existing;
    const map = new Map();
    return {{
      _ok: true,
      upsert(ev) {{
        if (!ev || !ev.id) return;
        const next = {{ ...map.get(ev.id), ...ev }};
        if (map.get(ev.id)?.raw || ev.raw) {{
          next.raw = {{ ...(map.get(ev.id)?.raw || {{}}), ...(ev.raw || {{}}) }};
        }}
        map.set(ev.id, next);
        return next;
      }},
      remove(id) {{ map.delete(id); }},
      all() {{ return Array.from(map.values()); }},
      get(id) {{ return map.get(id); }},
      clear() {{ map.clear(); }},
      size() {{ return map.size; }}
    }};
  }})(window["_wkStore_"+containerId]);
  window["_wkStore_"+containerId] = store;

  // ===== Recent places cache (only persist if street + postcode + country) =====
  const placeCache = JSON.parse(localStorage.getItem('wk_places') || '{{}}');

  function isCompletePlace(p) {{
    if (!p) return false;
    const street = p.street || p.road;
    const pc = p.postcode || p.post_code || p.postal_code;
    const country = p.country;
    return !!(street && pc && country); // city intentionally NOT required
  }}

  function pruneCache() {{
    let changed = false;
    for (const [k, pl] of Object.entries(placeCache)) {{
      if (!isCompletePlace(pl)) {{
        delete placeCache[k];
        changed = true;
      }}
    }}
    if (changed) localStorage.setItem('wk_places', JSON.stringify(placeCache));
  }}
  pruneCache();

  function savePlaceToCacheFromProps(p) {{
    // We don't have a "place_id" from Photon; use a synthetic cache key
    const key = (p.lon ?? '') + ',' + (p.lat ?? '') + '|' + (p.postcode ?? '') + '|' + (p.street ?? p.road ?? p.name ?? '');
    if (!isCompletePlace(p)) return;
    placeCache[key] = {{
      id: key,
      formatted: p.formatted || '',
      lat: p.lat, lon: p.lon,
      country: p.country,
      city: p.city || p.town || p.village || p.municipality || null,   // may be null
      street: p.street || p.road || null,
      postcode: p.postcode || p.post_code || p.postal_code || null,
    }};
    localStorage.setItem('wk_places', JSON.stringify(placeCache));
  }}

  function renderRecentPlaces() {{
    const wrap = document.getElementById('wk_recent');
    if (!wrap) return;
    wrap.innerHTML = '';
    const entries = Object.values(placeCache).filter(isCompletePlace).slice(-12).reverse();
    for (const pl of entries) {{
      const chip = document.createElement('span');
      chip.className = 'chip';
      chip.textContent = pl.formatted || [pl.street, pl.postcode, pl.country].filter(Boolean).join(', ');
      chip.title = 'Click to use this place';
      chip.onclick = () => {{
        window._photonBoot.setValue('wk_geo', pl.formatted || '');
        selectedPlace = {{ properties: {{ ...pl }} }};
        showLocError(false);
      }};
      wrap.appendChild(chip);
    }}
    wrap.style.display = entries.length ? 'flex' : 'none';
  }}

  // Current picked place (mirrors Photon selection)
  let selectedPlace = null;
  let _selectWatch = null;

  function showLocError(show) {{
    const el = document.getElementById('wk_loc_error');
    if (!el) return;
    el.textContent = errorText;
    el.style.display = show ? 'block' : 'none';
    const fb = document.getElementById('wk_location_fallback');
    if (fb) fb.style.display = show && {str(allow_manual_fallback).lower()} ? '' : 'none';
  }}

  // Mount Photon widget and start a tiny watcher to save selections to recent cache
  async function mountGeocoder(containerId = 'wk_geo') {{
    await window._photonBoot.mount({{
      containerId,
      lang: PHOTON_LANG,
      limit: PHOTON_LIMIT,
      debounceDelay: 200,
      photonUrl: PHOTON_URL,
      debug: PHOTON_DEBUG,
    }}).catch(console.error);

    // Start/refresh a short-interval watcher that mirrors Photon selection into local selectedPlace + cache
    if (_selectWatch) clearInterval(_selectWatch);
    let lastKey = null;
    _selectWatch = setInterval(() => {{
      try {{
        const sel = window._photonBoot.getSelected(containerId);
        if (!sel || !sel.properties) return;
        selectedPlace = sel;
        const p = sel.properties;
        const key = (p.lon ?? '') + ',' + (p.lat ?? '') + '|' + (p.postcode ?? '') + '|' + (p.street ?? p.road ?? p.name ?? '');
        if (key && key !== lastKey) {{
          savePlaceToCacheFromProps(p);
          renderRecentPlaces();
          lastKey = key;
        }}
      }} catch(_) {{}}
    }}, 300);

    renderRecentPlaces();
  }}

  function clearSelectionOverlay(cal) {{
    try {{
      if (cal && typeof cal.clearGridSelections === 'function') cal.clearGridSelections();
      else document.querySelectorAll('.toastui-calendar-grid-selection').forEach(n => n.remove());
    }} catch(_) {{}}
  }}

  function toISO(d) {{
    const v = d?.toDate?.() || d;
    try {{ return v instanceof Date ? v.toISOString() : new Date(v).toISOString(); }}
    catch(_) {{ return null; }}
  }}

  async function boot() {{
    await ensureCalendar();
    const Calendar = window.tui.Calendar;

    const cal = new Calendar('#' + containerId, {{
      usageStatistics: false,
      defaultView: 'week',
      useFormPopup: false, useDetailPopup: false,
      gridSelection: true, isReadOnly: false,
      week: {{ startDayOfWeek: 1, taskView: false, eventView: ['time'], hourStart: 6, hourEnd: 23, showNowIndicator: false }},
      calendars: [{{ id: 'week', name: 'Typical Week' }}],
      template: {{
        time:   (ev) => `${{ev.title || ''}}${{ev.location ? ' · ' + ev.location : ''}}`,
        allday: (ev) => `${{ev.title || ''}}${{ev.location ? ' · ' + ev.location : ''}}`,
      }},
    }});

    const calEl = await waitForEl('#' + containerId).catch(() => null);
    if (calEl) {{
      if (window["_wkRO_"+containerId]?.disconnect) window["_wkRO_"+containerId].disconnect();
      window["_wkRO_"+containerId] = new ResizeObserver(() => cal && cal.render());
      window["_wkRO_"+containerId].observe(calEl);
    }}

    cal.setDate(new Date());
    cal.setTheme({{
      common: {{ holiday: {{ color: '#111' }} }},
      week: {{ today: {{ color: '#111', backgroundColor: 'rgba(255, 255, 255, 0.00)', }}, pastTime: {{ color: '#111' }}, futureTime: {{ color: '#111' }} }},
    }});

    // Create (drag-select)
    cal.on('selectDateTime', ({{
      start, end
    }}) => {{
      api.openDialog({{ start: start?.toDate?.() || start, end: end?.toDate?.() || end }});
    }});

    // Click to edit
    cal.on('clickEvent', ({{
      event
    }}) => {{
      api.openDialog({{
        title: event.title, location: event.location,
        start: event.start?.toDate?.() || event.start,
        end:   event.end?.toDate?.() || event.end,
        editing: true, event
      }});
    }});

    // Drag/resize edits
    cal.on('beforeUpdateEvent', ({{
      event, changes
    }}) => {{
      const norm = (d) => d?.toDate?.() || d;
      const patch = {{ ...changes }};
      if ('start' in patch) patch.start = norm(patch.start);
      if ('end'   in patch) patch.end   = norm(patch.end);
      if ('title' in patch) Object.assign(patch, colorFor(patch.title));
      if (!('raw' in patch)) patch.raw = {{}};
      if (event.raw?.place && !patch.raw.place) patch.raw.place = event.raw.place;

      cal.updateEvent(event.id, event.calendarId, patch);

      const merged = {{
        ...event,
        ...patch,
        start: ('start' in patch) ? patch.start : (event.start?.toDate?.() || event.start),
        end:   ('end'   in patch) ? patch.end   : (event.end?.toDate?.() || event.end),
        raw:   {{ ...(event.raw || {{}}), ...(patch.raw || {{}}) }},
      }};
      store.upsert({{ ...merged, id: event.id, calendarId: event.calendarId }});
    }});

    // Buttons in dialog
    const dlg = document.getElementById(dialogId);
    document.getElementById('wk_cancel').onclick = () => {{
      api.closeDialog(); clearSelectionOverlay(cal);
      if (_selectWatch) {{ clearInterval(_selectWatch); _selectWatch = null; }}
    }};
    document.getElementById('wk_delete').onclick = () => {{
      if (api._draft.editing && api._draft.event) {{
        cal.deleteEvent(api._draft.event.id, api._draft.event.calendarId);
        store.remove(api._draft.event.id);
      }}
      api.closeDialog(); clearSelectionOverlay(cal);
      if (_selectWatch) {{ clearInterval(_selectWatch); _selectWatch = null; }}
    }};
    document.getElementById('wk_save').onclick = () => {{
      const title = document.getElementById('wk_title').value || '(untitled)';

      // Pull the latest selection from Photon at save time
      const sel = selectedPlace || window._photonBoot.getSelected('wk_geo');
      const props = sel?.properties || null;
      const labelFromPicker = props?.formatted || '';
      const manualFallbackEl = document.getElementById('wk_location_fallback');
      const manualFallback = manualFallbackEl?.value || '';

      // VALIDATION (street + postcode + country)
      const street   = props && (props.street || props.road);
      const postcode = props && (props.postcode || props.post_code || props.postal_code);
      const country  = props && props.country;
      const picked   = !!labelFromPicker;
      const complete = !!(street && postcode && country);

      if (requireComplete) {{
        if ((picked && !complete) || (!picked && !{str(allow_manual_fallback).lower()} && !manualFallback)) {{
          showLocError(true);
          return;  // block save
        }}
      }}
      showLocError(false);

      // Save to recent cache if complete
      if (props && complete) {{
        savePlaceToCacheFromProps(props);
        renderRecentPlaces();
      }}

      const locationLabel = labelFromPicker || manualFallback || '';
      const place = props ? {{
        id: props.id || props.place_id || null,
        formatted: props.formatted || labelFromPicker,
        lat: props.lat, lon: props.lon,
        country: props.country,
        city: props.city || props.town || props.village || props.municipality || null,
        street: props.street || props.road || null,
        postcode: props.postcode || props.post_code || props.postal_code || null,
      }} : (labelFromPicker ? {{ id: null, formatted: labelFromPicker }} : null);

      const data = {{
        title, location: locationLabel,
        start: api._draft.start, end: api._draft.end,
        isAllday: false, category: 'time',
        raw: {{ ...(api._draft.editing && api._draft.event?.raw ? api._draft.event.raw : {{}}), place }},
        ...colorFor(title),
      }};
      if (api._draft.editing && api._draft.event) {{
        cal.updateEvent(api._draft.event.id, api._draft.event.calendarId, data);
        const merged = {{
          ...api._draft.event,
          ...data,
          raw: {{ ...(api._draft.event.raw || {{}}), ...(data.raw || {{}}) }},
        }};
        store.upsert({{ ...merged, id: api._draft.event.id, calendarId: api._draft.event.calendarId }});
      }} else {{
        const id = String(Date.now());
        const ev = {{ id, calendarId: 'week', ...data }};
        cal.createEvents([ev]);
        store.upsert(ev);
      }}

      api.closeDialog(); clearSelectionOverlay(cal);
      if (_selectWatch) {{ clearInterval(_selectWatch); _selectWatch = null; }}
    }};

    // Public API bound to this instance
    const api = {{
      _draft: {{ start:null, end:null, editing:false, event:null }},
      openDialog({{title='', location='', start, end, editing=false, event=null}}) {{
        this._draft = {{ start, end, editing, event }};
        const d = document.getElementById(dialogId);
        document.getElementById('wk_title').value = title;
        document.getElementById('wk_title_text').textContent = editing ? 'Edit block' : 'Add block';
        document.getElementById('wk_delete').style.display = editing ? '' : 'none';
        document.getElementById('wk_time').textContent = `${{toLocal(start)}} → ${{toLocal(end)}}`;

        // Reset error & fallback input
        showLocError(false);
        const fb = document.getElementById('wk_location_fallback');
        if (fb) fb.value = '';

        mountGeocoder('wk_geo').then(() => {{
          const priorPlace = event?.raw?.place || null;
          selectedPlace = priorPlace ? {{ properties: priorPlace }} : null;
          window._photonBoot.setValue('wk_geo', priorPlace?.formatted || location || '');
        }});
        if (!d.open) d.showModal();
      }},
      closeDialog() {{
        const d = document.getElementById(dialogId);
        if (d?.open) d.close();
      }},
      collectSchedule() {{
        const evs = store.all();
        return evs.map(ev => ({{
          id: ev.id,
          title: ev.title || '',
          location_label: ev.location || '',
          start_iso: toISO(ev.start),
          end_iso: toISO(ev.end),
          place: ev.raw?.place || null,
        }}));
      }},
      async pushSchedule(url='/api/save-schedule') {{
        const data = this.collectSchedule();
        const res = await fetch(url, {{
          method: 'POST',
          headers: {{ 'content-type': 'application/json' }},
          body: JSON.stringify({{ events: data }}),
        }});
        return res.json();
      }},
      setEvents(events) {{
        try {{
          const existing = store.all();
          for (const ev of existing) store.remove(ev.id);
          (events || []).forEach((e, idx) => {{
            const id = e.id || String(Date.now() + idx);
            const mapped = {{
              id,
              calendarId: 'week',
              title: e.title || '',
              location: e.location_label || e.location || '',
              start: e.start || e.start_iso || new Date(),
              end:   e.end || e.end_iso || new Date(),
              isAllday: false, category: 'time',
              raw: {{ place: e.place || null }},
              ...colorFor(e.title || ''),
            }};
            store.upsert(mapped);
          }});
        }} catch (err) {{ console.warn('setEvents failed', err); }}
      }},
    }};

    // expose
    window[apiName] = api;

    // finalize render
    cal.render();
    setTimeout(()=>cal.render(), 50);
    setTimeout(()=>cal.render(), 250);
    new ResizeObserver(()=>cal.render()).observe(document.getElementById(containerId));
    window.addEventListener('resize', ()=>cal.render());

    // Clear error when typing manual fallback
    (function wireFallbackClear(){{
      const fb = document.getElementById('wk_location_fallback');
      if (fb) fb.addEventListener('input', () => showLocError(false));
    }})();

    return api;
  }}

  // kick it off
  boot();

}})({{
  containerId: {json.dumps(container_id)},
  dialogId: {json.dumps(dialog_id)},
}});
</script>
"""
        )

        self.container_id = container_id

    # ---------- Python helpers ----------
    async def collect(self) -> List[Dict[str, Any]]:
        return await ui.run_javascript(
            f'return (window["weekCal_{self.container_id}"]?.collectSchedule && window["weekCal_{self.container_id}"].collectSchedule()) || [];'
        )

    async def push(self, url: str = "/api/save-schedule") -> Any:
        return await ui.run_javascript(
            f'return window["weekCal_{self.container_id}"]?.pushSchedule({json.dumps(url)});'
        )

    async def open_dialog(
        self, start_iso: str, end_iso: str, title: str = "", location: str = ""
    ) -> None:
        await ui.run_javascript(
            'window["weekCal_%s"]?.openDialog(%s);'
            % (
                self.container_id,
                json.dumps(
                    {
                        "title": title,
                        "location": location,
                        "start": start_iso,
                        "end": end_iso,
                    }
                ),
            )
        )
