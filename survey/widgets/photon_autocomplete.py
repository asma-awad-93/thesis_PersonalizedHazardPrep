from __future__ import annotations
from nicegui import ui
import uuid
import json
from typing import Optional, Tuple, Dict, Any


def make_err_label(text="This field is required."):
    return ui.label(text).classes("text-red-600 text-sm mt-1").style("display:none;")


def scroll_to(qid: str):
    ui.run_javascript(
        f"""
        const el = document.querySelector('[data-qid="{qid}"]');
        if (el) el.scrollIntoView({{behavior: "smooth", block: "center"}});
        """
    )


_PHOTON_ASSETS_READY = False


def _ensure_photon_assets():
    """Load minimal styles + a tiny Photon-powered autocomplete bootloader once."""
    global _PHOTON_ASSETS_READY
    if _PHOTON_ASSETS_READY:
        return

    # Minimal CSS for an input + dropdown list
    ui.add_head_html(
        """
<style>
.autocomplete-container {
  position: relative;
  width: 100%;
  max-width: 100%;
  overflow: visible;            /* ensure the list can stick out */
}

.photon-ac-input {
  width: 100%;
  box-sizing: border-box;
  padding: 0.5rem 0.75rem;
  border: 1px solid #cbd5e1;
  border-radius: 0.5rem;
  position: relative;           /* create local stacking context */
  z-index: 10;                  /* input above background stuff */
}

.photon-ac-list {
  position: absolute;
  top: calc(100% + 0.25rem);    /* ⬅️ dropdown below the input */
  left: 0;
  right: 0;
  z-index: 20;                  /* ⬆️ above the input */
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 0.5rem;
  max-height: 16rem;
  overflow: auto;
  box-shadow: 0 10px 15px -3px rgba(0,0,0,.1), 0 4px 6px -2px rgba(0,0,0,.05);
}

.photon-ac-item { padding: 0.5rem 0.75rem; cursor: pointer; }
.photon-ac-item:hover, .photon-ac-item[aria-selected="true"] { background: #f3f4f6; }
.photon-ac-muted { color: #6b7280; font-size: .85em; }
.hidden { display:none; }
</style>
""",
        shared=True,
    )

    # Bootloader: keeps the same global shape as your previous _geoapifyBoot,
    # but talks to Photon and exposes { mount, getSelected, setValue }.
    ui.add_body_html(
        """
<script type="module">
if (!window._photonBoot) {
  window._photonBoot = (function() {

    const instances = new Map(); // id -> { inputEl, listEl, selected, opts }

    const debounce = (fn, wait) => {
      let t; return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), wait); };
    };

    const waitForEl = (id, timeoutMs = 10000) => new Promise((resolve, reject) => {
      const start = Date.now();
      (function tick() {
        const el = document.getElementById(id);
        if (el) return resolve(el);
        if (Date.now() - start > timeoutMs) return reject(new Error('Photon container not found: ' + id));
        requestAnimationFrame(tick);
      })();
    });

    const fmt = (props) => {
      // Build a human-readable line, similar to Geoapify's "formatted"
      const parts = [];
      if (props.name && props.name !== props.street) parts.push(props.name);
      const streetLine = [props.street, props.housenumber].filter(Boolean).join(' ');
      if (streetLine) parts.push(streetLine);
      const cityLine = [props.postcode, props.city].filter(Boolean).join(' ');
      if (cityLine) parts.push(cityLine);
      if (props.country) parts.push(props.country);
      return parts.join(', ');
    };

    const photonToStandardProps = (feature) => {
      const p = feature?.properties || {};
      const layer = p.type || p.osm_value; // photon uses 'type' like 'house','street', etc.
      const isStreetLayer =
        layer === "street" || layer === "highway" || layer === "residential";
    
      const street =
        p.street || p.road || (isStreetLayer ? p.name : null);
    
      const out = {
        name: p.name || null,
        housenumber: p.housenumber || null,
        house_number: p.housenumber || null,
        street,
        postcode: p.postcode || p.post_code || p.postal_code || null,
        city: p.city || p.town || p.village || p.municipality || p.locality || null,
        state: p.state || null,
        country: p.country || null,
        countrycode: p.countrycode || null,
        // keep all original props
        ...p,
      };
    
      // build a label like "4080 Milner Way Birmingham, AL 35242, USA"
      const parts = [];
      const streetLine = [out.housenumber, out.street].filter(Boolean).join(" ");
      if (streetLine) parts.push(streetLine);
      const cityLine = [out.city, out.state].filter(Boolean).join(", ");
      if (cityLine) parts.push(cityLine);
      const postCountry = [out.postcode, out.country].filter(Boolean).join(" ");
      if (postCountry) parts.push(postCountry);
      out.formatted = parts.join(" ");
    
      return out;
    };

    async function queryPhoton(baseUrl, q, { lang, limit, lon, lat, biasScale, debug } = {}) {
      if (!q) return { features: [] };
      const u = new URL(baseUrl, window.location.origin);
      u.searchParams.set('q', q);
      if (lang) u.searchParams.set('lang', lang);
      if (limit) u.searchParams.set('limit', String(limit));
      if (lon != null && lat != null) { u.searchParams.set('lon', String(lon)); u.searchParams.set('lat', String(lat)); }
      if (biasScale != null) u.searchParams.set('location_bias_scale', String(biasScale));
      if (debug) console.debug('[photon] GET', u.toString());
      const res = await fetch(u.toString(), { headers: { 'Accept': 'application/json' } });
      if (!res.ok) throw new Error('Photon request failed: ' + res.status);
      return res.json();
    }

    function mountList(container, onPick) {
      const listEl = document.createElement('div');
      listEl.className = 'photon-ac-list hidden';
      container.appendChild(listEl);

      let activeIndex = -1;
      const setActive = (idx) => {
        const items = listEl.querySelectorAll('.photon-ac-item');
        items.forEach((el, i) => el.setAttribute('aria-selected', String(i === idx)));
        activeIndex = idx;
      };

      const render = (features) => {
        listEl.innerHTML = '';
        if (!features || !features.length) { listEl.classList.add('hidden'); return; }
        features.forEach((ft, i) => {
          const props = photonToStandardProps(ft);
          const el = document.createElement('div');
          el.className = 'photon-ac-item';
          el.innerHTML = `
            <div>${props.formatted || ''}</div>
            <div class="photon-ac-muted">${(props.state || props.country || '')}</div>
          `;
          el.addEventListener('mousedown', (e) => { e.preventDefault(); onPick(ft, props); });
          listEl.appendChild(el);
        });
        listEl.classList.remove('hidden');
        setActive(-1);
      };

      const move = (delta) => {
        const items = listEl.querySelectorAll('.photon-ac-item');
        if (!items.length) return;
        let next = activeIndex + delta;
        if (next < -1) next = items.length - 1;
        if (next >= items.length) next = -1;
        setActive(next);
        if (next >= 0) items[next].scrollIntoView({ block: 'nearest' });
      };

      const pickActive = () => {
        const items = listEl.querySelectorAll('.photon-ac-item');
        if (activeIndex >= 0 && items[activeIndex]) items[activeIndex].dispatchEvent(new MouseEvent('mousedown'));
      };

      return { listEl, render, move, pickActive, hide: () => listEl.classList.add('hidden') };
    }

    async function mount(opts) {
      const {
        containerId,
        placeholder = 'Search address or place',
        initial = '',
        lang = 'en',
        limit = 7,
        debounceDelay = 200,
        // Point this to your Photon server. Examples:
        //   same-origin proxy: '/photon/api'
        //   direct: 'http://localhost:2322/api'
        photonUrl = '/api',
        // Optional biasing knobs:
        lon = null, lat = null, locationBiasScale = null,
        debug = false,
      } = opts || {};

      if (instances.has(containerId)) {
        const st = instances.get(containerId);
        if (initial) { st.inputEl.value = initial; }
        return st;
      }

      const container = await waitForEl(containerId);
      container.innerHTML = ''; // ensure empty

      const input = document.createElement('input');
      input.type = 'text';
      input.className = 'photon-ac-input';
      input.placeholder = placeholder;
      input.autocomplete = 'off';
      if (initial) input.value = initial;

      const dropdown = mountList(container, (feature, props) => {
        const state = instances.get(containerId);
        if (!state) return;
        input.value = props.formatted || '';
        state.selected = {
          type: 'Feature',
          geometry: feature.geometry,
          properties: props,
        };
        dropdown.hide();
      });

      container.appendChild(input);

      const doSearch = debounce(async () => {
        try {
          const q = input.value.trim();
          if (!q) { dropdown.render([]); return; }
          const json = await queryPhoton(
            photonUrl,
            q,
            { lang, limit, lon, lat, biasScale: locationBiasScale, debug }
          );
          dropdown.render(json.features || []);
        } catch (err) {
          console.error(err);
          dropdown.render([]);
        }
      }, debounceDelay);

      input.addEventListener('input', doSearch);
      input.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowDown') { e.preventDefault(); dropdown.move(+1); }
        else if (e.key === 'ArrowUp') { e.preventDefault(); dropdown.move(-1); }
        else if (e.key === 'Enter') { e.preventDefault(); dropdown.pickActive(); }
        else if (e.key === 'Escape') { dropdown.hide(); }
      });
      input.addEventListener('focus', doSearch);
      document.addEventListener('click', (e) => {
        if (!container.contains(e.target)) dropdown.hide();
      });

      const state = { inputEl: input, listEl: dropdown.listEl, selected: null, opts: { lang, limit, photonUrl } };
      instances.set(containerId, state);
      return state;
    }

    function getSelected(containerId) {
      return instances.get(containerId)?.selected || null;
    }

    function setValue(containerId, value) {
      const st = instances.get(containerId);
      if (st?.inputEl) {
        st.inputEl.value = value || '';
        // Reset selection when value is manually set
        if (st.selected) st.selected = null;
      }
    }

    return { mount, getSelected, setValue, _instances: instances };
  })();
}
</script>
        """,
        shared=True,
    )

    _PHOTON_ASSETS_READY = True


class PhotonAutocomplete:
    """NiceGUI wrapper for a Photon (komoot) powered autocomplete with completeness validation."""

    def __init__(
        self,
        *,
        id: str | None = None,
        placeholder: str = "Search address or place",
        initial_value: str = "",
        lang: str = "en",
        limit: int = 7,
        debounce_delay: int = 200,
        photon_url: str = "/api/photon",  # point to Photon server's /api endpoint
        classes: str = "w-full",
        hint: str | None = "Start typing the address, then pick from the list.",
        qid: Optional[str] = None,
        error_text: str = "Please select a complete address: street, postal code, city, and country.",
        # Note Photon does not provide 'city' information for some addresses
        require_fields: Tuple[str, ...] = ("street", "postcode", "country"),
        lon: float | None = None,  # optional bias
        lat: float | None = None,
        location_bias_scale: float | None = None,
        debug: bool = False,
    ):
        _ensure_photon_assets()
        self.id = id or f"photon_{uuid.uuid4().hex[:8]}"
        self.qid = qid or self.id
        self.require_fields = require_fields

        with ui.element("div").classes(f"autocomplete-container {classes}") as root:
            self._root = root
            root.props(f'data-qid="{self.qid}"')
            ui.html(f'<div id="{self.id}" class="autocomplete-container"></div>')
        if hint:
            ui.html(f"<small>{hint}</small>")
        self._error = make_err_label(error_text)

        # Mount the Photon widget
        ui.add_body_html(
            f"""
<script type="module">
  window._photonBoot.mount({{
    containerId: {json.dumps(self.id)},
    placeholder: {json.dumps(placeholder)},
    initial: {json.dumps(initial_value)},
    lang: {json.dumps(lang)},
    limit: {json.dumps(limit)},
    debounceDelay: {json.dumps(debounce_delay)},
    photonUrl: {json.dumps(photon_url)},
    lon: {json.dumps(lon)},
    lat: {json.dumps(lat)},
    locationBiasScale: {json.dumps(location_bias_scale)},
    debug: {json.dumps(bool(debug))},
  }}).catch(console.error);
</script>
"""
        )

    # ------- Public API (kept compatible with your previous usage) -------
    async def get_label(self) -> str:
        return await ui.run_javascript(
            f'return window._photonBoot?.getSelected("{self.id}")?.properties?.formatted || "";'
        )

    async def get_feature(self) -> dict | None:
        return await ui.run_javascript(
            f'return window._photonBoot?.getSelected("{self.id}")?.properties || null;'
        )

    async def set_value(self, text: str) -> None:
        await ui.run_javascript(
            f'window._photonBoot?.setValue("{self.id}", {json.dumps(text)});'
        )

    async def validate(
        self, *, show_error: bool = True, scroll: bool = True
    ) -> Tuple[bool, Optional[Dict[str, Any]]]:
        props = await self.get_feature()
        ok = self.is_complete(props)
        if show_error and self._error:
            self._error.style("display:none;" if ok else "display:block;")
            if not ok and scroll:
                scroll_to(self.qid)
        return ok, props

    # ------- Helpers -------
    def is_complete(self, props: Optional[Dict[str, Any]]) -> bool:
        if not props:
            return False

        def pick_city():
            return (
                props.get("city")
                or props.get("town")
                or props.get("village")
                or props.get("municipality")
            )

        def pick_street():
            return (
                props.get("street")
                or props.get("road")
                or (props.get("type") == "street" and props.get("name"))
            )

        def pick_postcode():
            return (
                props.get("postcode")
                or props.get("post_code")
                or props.get("postal_code")
            )

        values = {
            "city": pick_city(),
            "street": pick_street(),
            "postcode": pick_postcode(),
            "country": props.get("country"),
        }
        return all(values[f] for f in self.require_fields)

    def clear_error(self):
        if self._error:
            self._error.style("display:none;")
