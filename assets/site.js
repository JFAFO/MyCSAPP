/* MyCSAPP 原型：主题切换、正文字号、滚动进度、入场动画、移动端目录 */

(function () {
  "use strict";

  var root = document.documentElement;
  var reduceQuery = window.matchMedia("(prefers-reduced-motion: reduce)");

  /* 明暗主题 */
  document.querySelectorAll("[data-theme-toggle]").forEach(function (button) {
    button.addEventListener("click", function () {
      var next = root.dataset.theme === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try {
        localStorage.setItem("mycsapp-theme", next);
      } catch (error) {
        /* 隐私模式下 localStorage 不可用时，仅本次生效 */
      }
    });
  });

  /* 阅读缩放：⌘ / Ctrl + 滚轮，像 PDF 一样连续缩放 */
  var ZOOM_KEY = "mycsapp-zoom";
  var zoom = 1;

  try {
    var savedZoom = parseFloat(localStorage.getItem(ZOOM_KEY) || "1");
    if (Number.isFinite(savedZoom)) zoom = savedZoom;
  } catch (error) {
    /* 仅本次生效 */
  }

  zoom = Math.min(2.5, Math.max(0.7, zoom));
  root.style.setProperty("--reading-zoom", zoom.toFixed(2));

  document.addEventListener(
    "wheel",
    function (event) {
      if (!event.metaKey && !event.ctrlKey) return;
      event.preventDefault();

      var next = zoom - event.deltaY * 0.0012;
      next = Math.min(2.5, Math.max(0.7, next));
      if (Math.abs(next - zoom) < 0.002) return;

      zoom = next;
      root.style.setProperty("--reading-zoom", zoom.toFixed(2));

      try {
        localStorage.setItem(ZOOM_KEY, zoom.toFixed(2));
      } catch (error) {
        /* 仅本次生效 */
      }
    },
    { passive: false }
  );

  /* 阅读进度 */
  var ticking = false;

  function update() {
    ticking = false;
    var maxScroll = document.documentElement.scrollHeight - window.innerHeight;
    var progress = maxScroll > 0 ? Math.min(1, Math.max(0, window.scrollY / maxScroll)) : 0;
    root.style.setProperty("--progress", progress.toFixed(4));
  }

  function onScroll() {
    if (!ticking) {
      ticking = true;
      window.requestAnimationFrame(update);
    }
  }

  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll);
  update();

  /* 入场动画：只在浏览器支持且未要求减少动态时启用 */
  var reveals = document.querySelectorAll(".reveal");
  if (reveals.length && "IntersectionObserver" in window && !reduceQuery.matches) {
    document.body.classList.add("js-reveal");
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-in");
            observer.unobserve(entry.target);
          }
        });
      },
      { rootMargin: "0px 0px -12% 0px", threshold: 0.12 }
    );
    reveals.forEach(function (element) {
      observer.observe(element);
    });
  }

  /* 移动端目录抽屉 */
  var sidebar = document.querySelector("[data-sidebar]");
  var tocToggle = document.querySelector("[data-toc-toggle]");
  if (sidebar && tocToggle) {
    tocToggle.addEventListener("click", function () {
      var open = sidebar.dataset.open === "true";
      sidebar.dataset.open = String(!open);
      tocToggle.setAttribute("aria-expanded", String(!open));
    });

    sidebar.querySelectorAll(".toc__link").forEach(function (link) {
      link.addEventListener("click", function () {
        if (window.matchMedia("(max-width: 900px)").matches) {
          sidebar.dataset.open = "false";
          tocToggle.setAttribute("aria-expanded", "false");
        }
      });
    });
  }
})();
