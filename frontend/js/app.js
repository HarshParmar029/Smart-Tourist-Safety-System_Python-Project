/**
 * Shared frontend logic - sidebar nav, toast notifications, language switch.
 * Loaded on every page. Nothing here talks to the backend; the pages that
 * actually call the API (form.html, map.html, sos.html, dbpolice.html)
 * have their own fetch calls inline.
 */

/* =========================================
   1. NAVIGATION Logic
   ========================================= */
const ui = {
    sidebar: document.getElementById("mySidebar"),
    main: document.getElementById("main"),
    
    openNav: () => {
        ui.sidebar.style.width = "280px";
        // On mobile, maybe don't push main content, overlay it?
        // For now, keeping original push behavior but smoother
        if(window.innerWidth > 768) {
             ui.main.style.marginLeft = "280px";
        }
    },
    
    closeNav: () => {
        ui.sidebar.style.width = "0";
        ui.main.style.marginLeft = "0";
    }
};

// Expose to window for onclick handlers (legacy support)
window.openNav = ui.openNav;
window.closeNav = ui.closeNav;


/* =========================================
   2. TOAST NOTIFICATION SYSTEM (Replaces alert)
   ========================================= */
const toaster = {
    init: () => {
        // Create container if not exists
        if (!document.querySelector('.toast-container')) {
            const container = document.createElement('div');
            container.className = 'toast-container';
            document.body.appendChild(container);
        }
    },

    show: (message, type = 'info') => {
        toaster.init();
        const container = document.querySelector('.toast-container');

        const existing = [...container.querySelectorAll('.toast-message')]
            .find((toast) => toast.dataset.message === message);
        if (existing) {
            existing.classList.add('show');
            return;
        }

        while (container.querySelectorAll('.toast-message').length >= 3) {
            container.querySelector('.toast-message')?.remove();
        }

        // Create Toast Element
        const toast = document.createElement('div');
        toast.className = `toast-message ${type}`;
        toast.dataset.message = message;
        
        // Icon based on type
        const icons = {
            'success': '✅',
            'error': '❌',
            'info': 'ℹ️',
            'warning': '⚠️'
        };

        toast.innerHTML = `
            <span style="font-size: 1.2rem; margin-right: 12px;">${icons[type] || '✨'}</span>
            <span>${message}</span>
        `;

        container.appendChild(toast);

        // trigger animation next frame so the CSS transition actually fires
        requestAnimationFrame(() => {
            toast.classList.add('show');
        });

        // auto dismiss
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 400); // Wait for transition
        }, 5000);
    }
};
window.toaster = toaster;

// Override native alert globally for instant upgrade
window.alert = (msg) => toaster.show(msg, 'info');


/* =========================================
   3. TRANSLATION & DYNAMIC CONTENT
   ========================================= */
const translations = {
    en: {
        mainTitle: "Smart Tourist Safety System",
        mainDesc: "PWP — Programming With Python. Built by Harsh Parmar, ICT Semester 3, Marwadi University.",
        howTitle: "How This Works",
        footer: "PWP — Programming With Python • Built by Harsh Parmar, ICT Semester 3, Marwadi University",
        steps: [
            "Get a digital ID when you arrive in the locality.",
            "Check the map to see which areas are safe or risky.",
            "If something goes wrong, hit the SOS button to get help."
        ]
    }
};

function initTranslations() {
    const langSelect = document.getElementById('langSelect');
    if(!langSelect) return;

    langSelect.addEventListener('change', function () {
        const t = translations[this.value];
        if(!t) return;

        // Safely update specific elements
        const setText = (id, text) => {
            const el = document.getElementById(id);
            if(el) el.innerText = text;
        };

        setText('mainTitle', t.mainTitle);
        setText('mainDesc', t.mainDesc);
        setText('howTitle', t.howTitle);
        setText('footerText', t.footer);

        document.querySelectorAll(".step-text").forEach((el, i) => {
            if(t.steps[i]) el.innerText = t.steps[i];
        });

        // User Feedback
        toaster.show(`Language switched to ${this.options[this.selectedIndex].text}`, 'success');
    });
}


// Initialization
document.addEventListener('DOMContentLoaded', () => {
    initTranslations();
});

// PWA registration and offline SOS queue
if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
        navigator.serviceWorker.register("/sw.js").catch(() => {});
    });
}

window.queueOfflineSos = function (payload) {
    const queue = JSON.parse(localStorage.getItem("offline_sos_queue") || "[]");
    queue.push({ ...payload, queuedAt: new Date().toISOString() });
    localStorage.setItem("offline_sos_queue", JSON.stringify(queue));
};

async function flushOfflineSosQueue() {
    if (!navigator.onLine) return;
    const queue = JSON.parse(localStorage.getItem("offline_sos_queue") || "[]");
    if (!queue.length) return;
    const remaining = [];
    for (const payload of queue) {
        try {
            const response = await fetch("/api/sos", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            if (!response.ok) remaining.push(payload);
        } catch (_) {
            remaining.push(payload);
        }
    }
    localStorage.setItem("offline_sos_queue", JSON.stringify(remaining));
}

window.addEventListener("online", flushOfflineSosQueue);
window.addEventListener("DOMContentLoaded", flushOfflineSosQueue);

document.addEventListener("DOMContentLoaded", () => {
    if (!document.querySelector('link[rel="manifest"]')) {
        const manifest = document.createElement("link");
        manifest.rel = "manifest";
        manifest.href = "/manifest.webmanifest";
        document.head.appendChild(manifest);
    }
    if (!document.querySelector('link[rel="icon"]')) {
        const icon = document.createElement("link");
        icon.rel = "icon";
        icon.type = "image/svg+xml";
        icon.href = "/icons/icon.svg";
        document.head.appendChild(icon);
    }

    if (!document.title.includes("PWP")) {
        document.title = `${document.title} | PWP`;
    }
    const pwpFooterText =
        "PWP — Programming With Python • Built by Harsh Parmar, ICT Semester 3, Marwadi University";
    let footer = document.querySelector("footer");
    if (!footer) {
        footer = document.createElement("footer");
        footer.className = "text-center py-4";
        document.body.appendChild(footer);
    }
    footer.classList.add("pwp-footer");
    footer.innerHTML =
        '<p class="pwp-footer-text">' +
        pwpFooterText +
        "</p>";
});
