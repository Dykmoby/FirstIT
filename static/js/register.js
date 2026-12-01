const form = document.getElementById("receipt-form");
const formError = document.getElementById("form-error");
const submitButton = form.querySelector("button[type=submit]");

const MIN_AMOUNT = 1000;
const GENERIC_ERROR = "Не удалось отправить чек. Попробуйте ещё раз.";

function validateField(input) {
  const value = input.value.trim();
  if (!value) {
    return "Заполните поле.";
  }

  switch (input.name) {
    case "fn":
      return /^\d{16}$/.test(value) ? "" : "ФН состоит из 16 цифр.";
    case "fd":
      return /^\d{1,10}$/.test(value) ? "" : "ФД состоит из цифр, не больше 10.";
    case "fp":
      return /^\d{1,10}$/.test(value) ? "" : "ФП состоит из цифр, не больше 10.";
    case "purchased_at":
      if (value < input.min || value > input.max) {
        return "Дата покупки не входит в период акции.";
      }
      return new Date(value) > new Date() ? "Дата покупки не может быть в будущем." : "";
    case "amount":
      if (!/^\d+([.,]\d{1,2})?$/.test(value)) {
        return "Введите сумму, например 1500.00";
      }
      return Number(value.replace(",", ".")) < MIN_AMOUNT
        ? `Сумма чека должна быть не меньше ${MIN_AMOUNT} ₽.`
        : "";
  }
  return "";
}

function showFieldError(input, message) {
  const field = input.parentElement;
  field.classList.add("has-error");
  let error = field.querySelector(".field-error");
  if (!error) {
    error = document.createElement("p");
    error.className = "field-error";
    field.append(error);
  }
  error.textContent = message;
}

function clearFieldError(input) {
  const field = input.parentElement;
  field.classList.remove("has-error");
  field.querySelector(".field-error")?.remove();
}

function showFormError(message) {
  formError.textContent = message;
  formError.hidden = false;
}

function showServerErrors(errors) {
  for (const [name, messages] of Object.entries(errors)) {
    const input = form.elements[name];
    if (input) {
      showFieldError(input, messages.join(" "));
    } else {
      showFormError(messages.join(" "));
    }
  }
}

function showSuccess() {
  document.getElementById("register-card").hidden = true;
  document.getElementById("success").hidden = false;
}

function fillFromQr(qrInput) {
  const params = new URLSearchParams(qrInput.value.trim());
  const time = (params.get("t") || "").match(/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})/);
  const values = {
    fn: params.get("fn"),
    fd: params.get("i"),
    fp: params.get("fp"),
    amount: params.get("s"),
    purchased_at: time && `${time[1]}-${time[2]}-${time[3]}T${time[4]}:${time[5]}`,
  };

  const filled = Object.entries(values).filter(([, value]) => value);
  for (const [name, value] of filled) {
    form.elements[name].value = value;
    clearFieldError(form.elements[name]);
  }
  if (qrInput.value.trim() && filled.length === 0) {
    showFieldError(qrInput, "Не удалось разобрать строку QR-кода.");
  }
}

function validateForm() {
  let isValid = true;
  for (const input of form.querySelectorAll("input[name]:not([type=hidden])")) {
    const message = validateField(input);
    if (message) {
      showFieldError(input, message);
      isValid = false;
    } else {
      clearFieldError(input);
    }
  }
  return isValid;
}

form.addEventListener("input", (event) => {
  clearFieldError(event.target);
  if (event.target.id === "qr") {
    fillFromQr(event.target);
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  formError.hidden = true;
  if (!validateForm()) {
    return;
  }

  const data = new FormData(form);
  data.set("amount", data.get("amount").trim().replace(",", "."));

  submitButton.disabled = true;
  try {
    const response = await fetch(form.action, { method: "POST", body: data });
    if (response.status === 201) {
      showSuccess();
    } else if (response.status === 400) {
      showServerErrors((await response.json()).errors);
    } else {
      showFormError(GENERIC_ERROR);
    }
  } catch {
    showFormError(GENERIC_ERROR);
  } finally {
    submitButton.disabled = false;
  }
});
