const state = {
  customers: [],
  products: [],
  skus: [],
  orders: [],
};

const $ = (selector) => document.querySelector(selector);

function showToast(message, isError = false) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.className = `toast${isError ? " error" : ""}`;
  toast.style.display = "block";
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => {
    toast.style.display = "none";
  }, 2600);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || data.detail || "请求失败");
  }
  return data;
}

function formData(form) {
  return Object.fromEntries(new FormData(form).entries());
}

function optionHtml(items, labelFn) {
  if (!items.length) return '<option value="">暂无数据</option>';
  return items.map((item) => `<option value="${item.id}">${labelFn(item)}</option>`).join("");
}

function renderCustomers() {
  $("#customerList").innerHTML = state.customers.length
    ? state.customers
        .map(
          (customer) => `
            <div class="item">
              <strong>${customer.name}</strong>
              <div class="muted">${customer.phone} · ${customer.address}</div>
            </div>
          `
        )
        .join("")
    : '<div class="empty">还没有客户</div>';

  $("#orderCustomer").innerHTML = optionHtml(state.customers, (customer) => customer.name);
}

function renderProducts() {
  const productOptions = optionHtml(state.products, (product) => product.name);
  $("#skuForm select[name='product_id']").innerHTML = productOptions;
  $("#orderProduct").innerHTML = productOptions;

  $("#productList").innerHTML = state.products.length
    ? state.products
        .map((product) => {
          const skuTags = product.skus.length
            ? product.skus
                .map((sku) => `<span class="tag">${sku.color} / ${sku.size}</span>`)
                .join("")
            : '<span class="muted">还没有规格</span>';
          const price = product.price == null ? "未填单价" : `单价 ${product.price}`;
          return `
            <div class="item">
              <strong>${product.name}</strong>
              <div class="muted">${price}</div>
              <div class="tag-row">${skuTags}</div>
            </div>
          `;
        })
        .join("")
    : '<div class="empty">还没有产品</div>';

  updateOrderSkus();
}

function updateOrderSkus() {
  const productId = Number($("#orderProduct").value);
  const skus = state.skus.filter((sku) => sku.product_id === productId);
  const colors = [...new Set(skus.map((sku) => sku.color))];
  $("#orderColor").innerHTML = colors.length
    ? colors.map((color) => `<option value="${color}">${color}</option>`).join("")
    : '<option value="">暂无颜色</option>';
  renderSizeInputs();
}

function renderSizeInputs() {
  const productId = Number($("#orderProduct").value);
  const color = $("#orderColor").value;
  const skus = state.skus.filter((sku) => sku.product_id === productId && sku.color === color);

  $("#sizeInputs").innerHTML = skus.length
    ? skus
        .map(
          (sku) => `
            <label>
              ${sku.size}
              <input type="number" min="0" step="1" value="0" data-sku-id="${sku.id}" />
            </label>
          `
        )
        .join("")
    : '<div class="empty">请先给产品添加颜色和尺码规格</div>';
}

function renderOrders() {
  $("#orderTable").innerHTML = state.orders.length
    ? state.orders
        .map((order) => {
          const productText = order.groups.map((group) => group.product_name).join("；");
          const colorText = order.groups.map((group) => group.color).join("；");
          const sizeText = order.groups
            .map((group) => {
              const sizes = Object.entries(group.sizes)
                .map(([size, quantity]) => `${size}: ${quantity}`)
                .join(" / ");
              return `${group.product_name} ${group.color}（${sizes}）`;
            })
            .join("；");
          return `
            <tr>
              <td>${order.customer_name}</td>
              <td>${productText}</td>
              <td>${colorText}</td>
              <td>${sizeText}</td>
              <td>${order.total_quantity}</td>
              <td>${order.created_at}</td>
            </tr>
          `;
        })
        .join("")
    : '<tr><td colspan="6" class="empty">还没有订单</td></tr>';
}

async function loadAll() {
  const [customers, products, skus, orders] = await Promise.all([
    api("/customers"),
    api("/products"),
    api("/skus"),
    api("/orders"),
  ]);
  state.customers = customers;
  state.products = products;
  state.skus = skus;
  state.orders = orders;
  renderCustomers();
  renderProducts();
  renderOrders();
}

$("#customerForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api("/customers", { method: "POST", body: JSON.stringify(formData(event.target)) });
    event.target.reset();
    await loadAll();
    showToast("客户已创建");
  } catch (error) {
    showToast(error.message, true);
  }
});

$("#productForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api("/products", { method: "POST", body: JSON.stringify(formData(event.target)) });
    event.target.reset();
    await loadAll();
    showToast("产品已创建");
  } catch (error) {
    showToast(error.message, true);
  }
});

$("#skuForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api("/skus", { method: "POST", body: JSON.stringify(formData(event.target)) });
    event.target.reset();
    await loadAll();
    showToast("规格已创建");
  } catch (error) {
    showToast(error.message, true);
  }
});

$("#orderForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const items = [...$("#sizeInputs").querySelectorAll("input[data-sku-id]")]
    .map((input) => ({ sku_id: Number(input.dataset.skuId), quantity: Number(input.value || 0) }))
    .filter((item) => item.quantity > 0);

  try {
    await api("/orders", {
      method: "POST",
      body: JSON.stringify({ customer_id: Number($("#orderCustomer").value), items }),
    });
    event.target.reset();
    await loadAll();
    showToast("订单已提交");
  } catch (error) {
    showToast(error.message, true);
  }
});

$("#orderProduct").addEventListener("change", updateOrderSkus);
$("#orderColor").addEventListener("change", renderSizeInputs);
$("#refreshBtn").addEventListener("click", () => loadAll().catch((error) => showToast(error.message, true)));

loadAll().catch((error) => showToast(error.message, true));
