// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

(() => {
    const darkThemes = ['ayu', 'navy', 'coal'];
    const root = document.documentElement;
    const isLightTheme = () => !darkThemes.some(theme => root.classList.contains(theme));
    const lastThemeWasLight = isLightTheme();

    const theme = lastThemeWasLight ? 'default' : 'dark';
    mermaid.initialize({ startOnLoad: true, theme });

    // Observe the applied theme, including Auto, rather than version-specific button IDs.
    // Reload so Mermaid reparses its source with the new color family.
    new MutationObserver(() => {
        if (isLightTheme() !== lastThemeWasLight) {
            window.location.reload();
        }
    }).observe(root, { attributes: true, attributeFilter: ['class'] });
})();
