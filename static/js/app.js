
var root = document.documentElement;

function paintThemeIcon() {
  var icon = document.querySelector("#themeBtn i");
  if (icon === null) {
    return;
  }
  if (root.dataset.theme === "light") {
    icon.className = "bi bi-sun-fill";
  } else {
    icon.className = "bi bi-moon-stars-fill";
  }
}

var themeButton = document.getElementById("themeBtn");
if (themeButton !== null) {
  themeButton.addEventListener("click", function () {
    if (root.dataset.theme === "light") {
      root.dataset.theme = "dark";
    } else {
      root.dataset.theme = "light";
    }
    try {
      localStorage.setItem("dd-theme", root.dataset.theme);
    } catch (error) {

    }
    location.reload();
  });
}
paintThemeIcon();

var menuButton = document.getElementById("menuBtn");
if (menuButton !== null) {
  menuButton.addEventListener("click", function () {
    document.body.classList.add("menu");
  });
}
var scrim = document.getElementById("scrim");
if (scrim !== null) {
  scrim.addEventListener("click", function () {
    document.body.classList.remove("menu");
  });
}

function setupToast(toast) {
  function closeToast() {
    toast.classList.add("out");
    setTimeout(function () { toast.remove(); }, 320);
  }
  var closeButton = toast.querySelector(".toast-x");
  if (closeButton !== null) {
    closeButton.addEventListener("click", closeToast);
  }
  setTimeout(closeToast, 6000);
}
var toasts = document.querySelectorAll(".toast");
for (var i = 0; i < toasts.length; i++) {
  setupToast(toasts[i]);
}

function setupConfirmForm(form) {
  form.addEventListener("submit", function (event) {
    var answeredYes = confirm(form.dataset.confirm);
    if (answeredYes === false) {
      event.preventDefault();
    }
  });
}
var confirmForms = document.querySelectorAll("form[data-confirm]");
for (var j = 0; j < confirmForms.length; j++) {
  setupConfirmForm(confirmForms[j]);
}

function startCounter(element) {
  var target = parseFloat(element.dataset.count);
  if (isNaN(target)) {
    return;
  }
  var finalText = element.textContent;
  var isPlainCount = element.dataset.int === "1";
  var hasPaise = finalText.indexOf(".") !== -1;

  var decimals = 0;
  if (hasPaise && isPlainCount === false) {
    decimals = 2;
  }
  var prefix = "₹";
  if (isPlainCount) {
    prefix = "";
  }

  var step = 0;
  var totalSteps = 30;
  var timer = setInterval(function () {
    step = step + 1;
    if (step >= totalSteps) {
      element.textContent = finalText;
      clearInterval(timer);
      return;
    }
    var currentValue = target * step / totalSteps;
    element.textContent = prefix + currentValue.toLocaleString("en-IN", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals
    });
  }, 30);
}

var reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
if (reducedMotion === false) {
  var counters = document.querySelectorAll("[data-count]");
  for (var k = 0; k < counters.length; k++) {
    startCounter(counters[k]);
  }
}

var payModal = document.getElementById("payModal");

function getTodayText() {

  var now = new Date();
  var year = now.getFullYear();
  var month = String(now.getMonth() + 1).padStart(2, "0");
  var day = String(now.getDate()).padStart(2, "0");
  return year + "-" + month + "-" + day;
}

function openPayModal(button) {
  document.getElementById("payForm").action = button.dataset.action;
  document.getElementById("payFor").textContent = button.dataset.name + " · due " + button.dataset.due;
  document.getElementById("payAmount").value = button.dataset.amount;
  document.getElementById("payDate").value = getTodayText();
  document.getElementById("payNext").textContent = "The next due date will move forward automatically.";
  payModal.classList.add("open");
  payModal.setAttribute("aria-hidden", "false");
  setTimeout(function () { document.getElementById("payAmount").focus(); }, 50);
}

function closePayModal() {
  if (payModal !== null) {
    payModal.classList.remove("open");
    payModal.setAttribute("aria-hidden", "true");
  }
}

document.addEventListener("click", function (event) {
  var payButton = event.target.closest(".js-pay");
  if (payButton !== null && payModal !== null) {
    openPayModal(payButton);
  }
  var clickedClose = event.target.closest("[data-close]");
  if (clickedClose !== null || event.target === payModal) {
    closePayModal();
  }
});

document.addEventListener("keydown", function (event) {
  if (event.key === "Escape") {
    closePayModal();
  }
});

function getCssColor(variableName) {
  return getComputedStyle(root).getPropertyValue(variableName).trim();
}

function readJsonFromPage(elementId) {
  var element = document.getElementById(elementId);
  if (element === null) {
    return null;
  }
  return JSON.parse(element.textContent);
}

function drawCharts() {
  Chart.defaults.font.family = "'Plus Jakarta Sans', sans-serif";
  Chart.defaults.color = getCssColor("--muted");

  var categoryData = readJsonFromPage("chartCat");
  var categoryCanvas = document.getElementById("catChart");
  if (categoryCanvas !== null && categoryData !== null) {
    new Chart(categoryCanvas, {
      type: "doughnut",
      data: {
        labels: categoryData.labels,
        datasets: [{
          data: categoryData.values,
          backgroundColor: categoryData.colors,
          borderWidth: 3,
          borderColor: getCssColor("--bg2"),
          hoverOffset: 8
        }]
      },
      options: {
        cutout: "72%",
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        animation: { duration: 1100 }
      }
    });
  }

  var trendData = readJsonFromPage("chartTrend");
  var trendCanvas = document.getElementById("trendChart");
  if (trendCanvas !== null && trendData !== null) {
    var context = trendCanvas.getContext("2d");
    var gradient = context.createLinearGradient(0, 0, 0, 280);
    gradient.addColorStop(0, "#a78bfa");
    gradient.addColorStop(1, "#ff6b8b");
    new Chart(trendCanvas, {
      type: "bar",
      data: {
        labels: trendData.labels,
        datasets: [{
          data: trendData.values,
          backgroundColor: gradient,
          borderRadius: 10,
          borderSkipped: false,
          maxBarThickness: 44
        }]
      },
      options: {
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { grid: { display: false } },
          y: { beginAtZero: true, grid: { color: getCssColor("--border") }, border: { display: false } }
        }
      }
    });
  }
}

if (window.Chart) {
  drawCharts();
}

function formatMoney(number) {
  return "₹" + number.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function initExpenseForm() {
  var form = document.querySelector(".form-card");
  if (form === null) {
    return;
  }

  var categoryInfo = readJsonFromPage("categoryInfo");

  var paymentsPerYear = { weekly: 52, monthly: 12, quarterly: 4, half_yearly: 2, yearly: 1 };
  var frequencyWords = { weekly: "weekly", monthly: "monthly", quarterly: "quarterly", half_yearly: "half-yearly", yearly: "yearly" };

  function updatePreview() {
    var amount = parseFloat(form.elements["amount"].value) || 0;
    var frequency = form.elements["frequency"].value;
    var dueDateText = form.elements["next_due_date"].value;
    var categoryId = form.elements["category"].value;

    var name = form.elements["name"].value;
    if (name === "") {
      name = "Your expense";
    }
    document.getElementById("pvName").textContent = name;
    document.getElementById("pvAmt").textContent = formatMoney(amount);
    document.getElementById("pvFreq").textContent = "/ " + frequencyWords[frequency];
    document.getElementById("pvMonthly").textContent = "≈ " + formatMoney(amount * paymentsPerYear[frequency] / 12) + " / month";
    document.getElementById("pvYearly").textContent = "≈ " + formatMoney(amount * paymentsPerYear[frequency]) + " / year";

    var categoryLabel = "Category";
    var categoryColor = "#7c5cff";
    if (categoryInfo[categoryId] !== undefined) {
      categoryLabel = categoryInfo[categoryId].label;
      categoryColor = categoryInfo[categoryId].color;
    }
    document.getElementById("pvCat").textContent = categoryLabel;
    document.getElementById("pvCard").style.setProperty("--c", categoryColor);

    if (dueDateText !== "") {
      var dueDate = new Date(dueDateText + "T00:00:00");
      var todayMidnight = new Date(new Date().toDateString());
      var daysLeft = Math.round((dueDate - todayMidnight) / (1000 * 60 * 60 * 24));

      document.querySelector("#pvTile b").textContent = dueDate.toLocaleString("en", { month: "short" });
      document.querySelector("#pvTile i").textContent = String(dueDate.getDate()).padStart(2, "0");

      var state = "ok";
      if (daysLeft < 0) {
        state = "overdue";
      } else if (daysLeft <= 7) {
        state = "soon";
      }
      document.getElementById("pvTile").className = "dtile " + state;
      document.getElementById("pvChip").className = "chip chip-" + state;

      var chipText = "Due in " + daysLeft + " days";
      if (daysLeft === -1) {
        chipText = "Overdue by 1 day";
      } else if (daysLeft < -1) {
        chipText = "Overdue by " + (-daysLeft) + " days";
      } else if (daysLeft === 0) {
        chipText = "Due today";
      } else if (daysLeft === 1) {
        chipText = "Due tomorrow";
      }
      document.getElementById("pvChip").textContent = chipText;
    }
  }

  var userEditedDueDate = form.elements["next_due_date"].value !== "";
  form.elements["next_due_date"].addEventListener("input", function () {
    userEditedDueDate = true;
  });
  form.elements["start_date"].addEventListener("change", function () {
    if (userEditedDueDate === false) {
      form.elements["next_due_date"].value = form.elements["start_date"].value;
      updatePreview();
    }
  });

  var watchedFields = ["name", "category", "amount", "frequency", "next_due_date"];
  for (var n = 0; n < watchedFields.length; n++) {
    form.elements[watchedFields[n]].addEventListener("input", updatePreview);
    form.elements[watchedFields[n]].addEventListener("change", updatePreview);
  }

  updatePreview();
}
