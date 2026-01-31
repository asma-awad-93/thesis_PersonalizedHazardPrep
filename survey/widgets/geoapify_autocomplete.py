from __future__ import annotations
from nicegui import ui
import uuid
import json
from typing import Optional, Tuple, Dict, Any


# If you already have these in ui_helpers, you can import them instead:
# from survey.ui_helpers import err_label as make_err_label, scroll_to
def make_err_label(text="This field is required."):
    return ui.label(text).classes("text-red-600 text-sm mt-1").style("display:none;")


def scroll_to(qid: str):
    ui.run_javascript(
        f"""
        const el = document.querySelector('[data-qid="{qid}"]');
        if (el) el.scrollIntoView({{behavior: "smooth", block: "center"}});
    """
    )


_ASSETS_READY = False


def _ensure_assets():
    """Load CSS and a tiny JS bootloader exactly once."""
    global _ASSETS_READY
    if _ASSETS_READY:
        return

    # 1) CSS (shared once)
    ui.add_head_html(
        """
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@geoapify/geocoder-autocomplete@2.2.0/styles/minimal.css">
<style>
  /* Stretch widget to parent width everywhere */
  .autocomplete-container { position: relative; width: 100%; max-width: 100%; min-width: 100%; }
  .geoapify-autocomplete-input,
  .geoapify-autocomplete-input input,
  .geoapify-autocomplete-results { width: 100% !important; max-width: 100% !important; min-width: 100%; }
</style>
""",
        shared=True,
    )

    # 2) Bootloader: a single global that mounts widgets & gives you values
    ui.add_body_html(
        """
<script type="module">
if (!window._geoapifyBoot) {
  window._geoapifyBoot = (function() {
    const CDN = 'https://cdn.jsdelivr.net/npm/@geoapify/geocoder-autocomplete@2.2.0/dist/index.min.esm.js';
    let modPromise = null;
    const instances = new Map(); // id -> { ac, selected }

    function waitForEl(id, timeoutMs = 10000) {
      return new Promise((resolve, reject) => {
        const start = Date.now();
        (function tick() {
          const el = document.getElementById(id);
          if (el) return resolve(el);
          if (Date.now() - start > timeoutMs) return reject(new Error('Geoapify container not found: ' + id));
          requestAnimationFrame(tick);
        })();
      });
    }

    async function load() {
      if (!modPromise) modPromise = import(CDN);
      return modPromise;
    }

    async function mount(opts) {
      const {
        containerId,
        placeholder = 'Search address or place',
        lang = 'en',
        limit = 7,
        debounceDelay = 200,
        proxyAutocomplete = '/api/geocode/autocomplete',
        proxyDetails = '/api/place-details',
        initial = '',
        addDetails = true,
      } = opts || {};

      // ✅ If already mounted for this container, just reuse it
      if (instances.has(containerId)) {
        const st = instances.get(containerId);
        if (initial && st?.ac?.setValue) st.ac.setValue(initial);
        return st;
      }

      const container = await waitForEl(containerId);
      const { GeocoderAutocomplete } = await load();
      const ac = new GeocoderAutocomplete(container, '', {
        placeholder, debounceDelay, addDetails, lang, limit,
      });
      if (proxyAutocomplete) ac.setGeocoderUrl(proxyAutocomplete);
      if (proxyDetails)     ac.setPlaceDetailsUrl(proxyDetails);

      const state = { ac, selected: null };
      ac.on('select', (feature) => { state.selected = feature; });
      if (initial && ac.setValue) ac.setValue(initial);

      instances.set(containerId, state);
      return state;
    }

    function getSelected(containerId) {
      return instances.get(containerId)?.selected || null;
    }

    function setValue(containerId, value) {
      const st = instances.get(containerId);
      if (st?.ac?.setValue) st.ac.setValue(value || '');
    }

    return { mount, getSelected, setValue, _instances: instances };
  })();
}
</script>
    """,
        shared=True,
    )

    _ASSETS_READY = True


class GeoapifyAutocomplete:
    """NiceGUI wrapper for the Geoapify autocomplete with simple completeness validation."""

    def __init__(
        self,
        *,
        id: str | None = None,
        placeholder: str = "Search address or place",
        initial_value: str = "",
        lang: str = "en",
        limit: int = 7,
        debounce_delay: int = 200,
        proxy_autocomplete: str = "/api/geocode/autocomplete",
        proxy_details: str = "/api/place-details",
        classes: str = "w-full",
        hint: str | None = "Start typing the address, then pick from the list.",
        qid: Optional[str] = None,  # for scroll target & error association
        error_text: str = "Please select a complete address: street, postal code, city, and country.",
        require_fields: Tuple[str, ...] = ("street", "postcode", "city", "country"),
    ):
        _ensure_assets()
        self.id = id or f"geoac_{uuid.uuid4().hex[:8]}"
        self.qid = qid or self.id
        self.require_fields = require_fields

        # Root container (scroll target)
        with ui.element("div").classes(f"autocomplete-container {classes}") as root:
            self._root = root
            root.props(f'data-qid="{self.qid}"')
            ui.html(f'<div id="{self.id}" class="autocomplete-container"></div>')
        if hint:
            ui.html(f"<small>{hint}</small>")
        self._error = make_err_label(error_text)

        # Mount widget
        ui.add_body_html(
            f"""
<script type="module">
  window._geoapifyBoot.mount({{
    containerId: {json.dumps(self.id)},
    placeholder: {json.dumps(placeholder)},
    initial: {json.dumps(initial_value)},
    lang: {json.dumps(lang)},
    limit: {json.dumps(limit)},
    debounceDelay: {json.dumps(debounce_delay)},
    proxyAutocomplete: {json.dumps(proxy_autocomplete)},
    proxyDetails: {json.dumps(proxy_details)},
  }}).catch(console.error);
</script>
"""
        )

    # ------- Public API -------
    async def get_label(self) -> str:
        return await ui.run_javascript(
            f'return window._geoapifyBoot?.getSelected("{self.id}")?.properties?.formatted || "";'
        )

    async def get_feature(self) -> dict | None:
        return await ui.run_javascript(
            f'return window._geoapifyBoot?.getSelected("{self.id}")?.properties || null;'
        )

    async def set_value(self, text: str) -> None:
        await ui.run_javascript(
            f'window._geoapifyBoot?.setValue("{self.id}", {json.dumps(text)});'
        )

    async def validate(
        self, *, show_error: bool = True, scroll: bool = True
    ) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Check if the selected address includes required fields."""
        props = await self.get_feature()
        ok = self.is_complete(props)
        if show_error and self._error:
            self._error.style("display:none;" if ok else "display:block;")
            if not ok and scroll:
                scroll_to(self.qid)
        return ok, props

    # ------- Helpers -------
    def is_complete(self, props: Optional[Dict[str, Any]]) -> bool:
        """Return True if props contains required address parts (with fallbacks)."""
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
            # Geoapify typically uses 'street'; some records expose 'road'
            return props.get("street") or props.get("road")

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
