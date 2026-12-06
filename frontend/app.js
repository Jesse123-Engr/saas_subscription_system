
const API_URL = "http://127.0.0.1:8000";

// Customer Login
const loginForm = document.getElementById("loginForm");

if (loginForm) {
    loginForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;
        const message = document.getElementById("message");
        const loginBtn = document.getElementById("loginBtn");

        message.textContent = "";
        loginBtn.disabled = true;
        loginBtn.textContent = "Logging in...";

        try {
            const response = await fetch(`${API_URL}/customers/login`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    email: email,
                    password: password
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "Login failed");
            }

            localStorage.setItem("access_token", data.access_token);
            localStorage.setItem("customer_id", data.customer_id);
            localStorage.setItem("customer_name", data.full_name);

            message.style.color = "green";
            message.textContent = "Login successful! Redirecting...";

            setTimeout(() => {
                window.location.href = "dashboard.html";
            }, 1000);

        } catch (error) {
            message.style.color = "red";
            message.textContent = error.message;

        } finally {
            loginBtn.disabled = false;
            loginBtn.textContent = "Log In";
        }
    });
}

// Customer Registration
const registerForm = document.getElementById("registerForm");

if (registerForm) {
    registerForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const full_name = document.getElementById("full_name").value.trim();
        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;
        const confirm_password = document.getElementById("confirm_password").value;

        const message = document.getElementById("message");
        const registerBtn = document.getElementById("registerBtn");

        if (password !== confirm_password) {
            message.style.color = "red";
            message.textContent = "Passwords do not match.";
            return;
        }

        message.textContent = "";
        registerBtn.disabled = true;
        registerBtn.textContent = "Creating Account...";

        try {
            const response = await fetch(`${API_URL}/customers/register`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    full_name: full_name,
                    email: email,
                    password: password
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    typeof data.detail === "string"
                        ? data.detail
                        : "Registration failed. Please try again."
                );
            }

            message.style.color = "green";
            message.textContent = "Account created successfully! Redirecting to login...";

            setTimeout(() => {
                window.location.href = "index.html";
            }, 1500);

        } catch (error) {
            message.style.color = "red";
            message.textContent = error.message;

        } finally {
            registerBtn.disabled = false;
            registerBtn.textContent = "Create Account";
        }
    });
}

// Customer Dashboard
const plansContainer = document.getElementById("plansContainer");

if (plansContainer) {
    const token = localStorage.getItem("access_token");
    const customerName = localStorage.getItem("customer_name");

    const subscriptionInfo = document.getElementById("subscriptionInfo");
    const dashboardMessage = document.getElementById("dashboardMessage");

    if (!token) {
        window.location.href = "index.html";
    } else {
        document.getElementById("customerName").textContent =
            customerName || "Customer";

        loadDashboard();
    }

    async function loadDashboard() {
        try {
            await loadSubscriptions();
            await loadPlans();
        } catch (error) {
            dashboardMessage.style.color = "red";
            dashboardMessage.textContent = error.message;
        }
    }

    async function loadSubscriptions() {
        const response = await fetch(`${API_URL}/subscriptions/`, {
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Could not load subscriptions.");
        }

        if (!data.length) {
            subscriptionInfo.innerHTML =
                "<p>You do not have any subscriptions yet.</p>";
            return;
        }

        const subscription = data[0];

        subscriptionInfo.innerHTML = `
            <p><strong>Subscription ID:</strong> ${subscription.id}</p>
            <p><strong>Plan ID:</strong> ${subscription.plan_id}</p>
            <p><strong>Status:</strong> ${subscription.status}</p>
            <p><strong>Start Date:</strong> ${subscription.start_date
                ? new Date(subscription.start_date).toLocaleDateString()
                : "Not started"}</p>
            <p><strong>End Date:</strong> ${subscription.end_date
                ? new Date(subscription.end_date).toLocaleDateString()
                : "Not available"}</p>
        `;
    }

    async function loadPlans() {
        const response = await fetch(`${API_URL}/plans/`);
        const plans = await response.json();

        if (!response.ok) {
            throw new Error("Could not load subscription plans.");
        }

        plansContainer.innerHTML = "";

        if (!plans.length) {
            plansContainer.innerHTML = "<p>No subscription plans available.</p>";
            return;
        }

        plans.forEach(plan => {
            const card = document.createElement("div");
            card.className = "plan-card";

            card.innerHTML = `
                <h3>${plan.name}</h3>
                <p>${plan.description || "Subscription plan"}</p>
                <div class="plan-price">
                    ₦${Number(plan.price).toLocaleString("en-NG")}
                </div>
                <p>Billing Cycle: ${plan.billing_cycle}</p>
                <p>Duration: ${plan.duration_days} days</p>
                <button class="subscribe-btn">Subscribe Now</button>
            `;

            const button = card.querySelector(".subscribe-btn");

            if (plan.is_active === false) {
                button.disabled = true;
                button.textContent = "Unavailable";
            } else {
                button.addEventListener("click", () => {
                    subscribeToPlan(plan.id, button);
                });
            }

            plansContainer.appendChild(card);
        });
    }

    async function subscribeToPlan(planId, button) {
        try {
            dashboardMessage.style.color = "#2563eb";
            dashboardMessage.textContent = "Creating your subscription...";

            button.disabled = true;
            button.textContent = "Please wait...";

            const createResponse = await fetch(
                `${API_URL}/subscriptions/?plan_id=${planId}`,
                {
                    method: "POST",
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                }
            );

            const subscription = await createResponse.json();

            if (!createResponse.ok) {
                throw new Error(
                    subscription.detail || "Could not create subscription."
                );
            }

            dashboardMessage.textContent = "Initializing payment...";

            const paymentResponse = await fetch(
                `${API_URL}/subscriptions/${subscription.id}/pay`,
                {
                    method: "POST",
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                }
            );

            const payment = await paymentResponse.json();

            if (!paymentResponse.ok) {
                throw new Error(
                    payment.detail || "Could not initialize payment."
                );
            }

            window.location.href = payment.authorization_url;

        } catch (error) {
            dashboardMessage.style.color = "red";
            dashboardMessage.textContent = error.message;

            button.disabled = false;
            button.textContent = "Subscribe Now";
        }
    }

    // Logout
    document.getElementById("logoutBtn").addEventListener("click", function () {
        localStorage.removeItem("access_token");
        localStorage.removeItem("customer_id");
        localStorage.removeItem("customer_name");

        window.location.href = "index.html";
    });
}
