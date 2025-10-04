// script.js (Complete and Corrected with Recommendation API Call)

// Function to handle the recommendation popup
const recommendationPopup = document.getElementById('recommendation-popup');
const closePopupBtn = document.getElementById('close-popup-btn');

function showRecommendationPopup(items) {
    const recommendationGrid = document.getElementById('recommendation-grid');
    recommendationGrid.innerHTML = '';
    
    if (items && items.length > 0) {
        // Display a header for the popup
        recommendationGrid.innerHTML = '<h3>Recommended for You:</h3>';
        
        items.forEach(item => {
            const itemElement = document.createElement('div');
            itemElement.classList.add('recommended-item');
            itemElement.innerHTML = `
                <img src="/static/images/${item.image}" alt="${item.name}">
                <h4>${item.name}</h4>
                <p>₹${item.price.toFixed(2)}</p>
                <button class="add-to-cart-btn" 
                    data-id="${item.id}" 
                    data-name="${item.name}" 
                    data-price="${item.price}" 
                    data-image="${item.image}">
                    Add to Cart
                </button>
            `;
            recommendationGrid.appendChild(itemElement);
        });
        recommendationPopup.classList.add('show');
        
        // Auto-hide the popup after 6 seconds
        setTimeout(() => {
            recommendationPopup.classList.remove('show');
        }, 6000); // 6000 milliseconds = 6 seconds
    }
}

closePopupBtn?.addEventListener('click', () => {
    recommendationPopup.classList.remove('show');
});

// Toast message function
function showToast(message) {
    const toast = document.createElement('div');
    toast.classList.add('toast-message');
    toast.textContent = message;
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.classList.add('show');
    }, 100);

    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => {
            document.body.removeChild(toast);
        }, 500);
    }, 3000);
}

// Cart functionality
const cartSidebar = document.getElementById('cart-sidebar');
const openCartBtn = document.getElementById('open-cart-btn');
const closeCartBtn = document.getElementById('close-cart-btn');
const cartItemsContainer = document.getElementById('cart-items');
const cartTotalElement = document.getElementById('cart-total');
const checkoutBtn = document.getElementById('checkout-btn');

let cart = [];

function updateCartDisplay() {
    // This handles the sidebar cart display
    if (!cartItemsContainer || !cartTotalElement) return;

    cartItemsContainer.innerHTML = '';
    let total = 0;
    if (cart.length === 0) {
        cartItemsContainer.innerHTML = '<p style="text-align:center;">Your cart is empty.</p>';
        if (checkoutBtn) checkoutBtn.disabled = true;
    } else {
        cart.forEach(item => {
            const itemElement = document.createElement('div');
            itemElement.classList.add('cart-item');
            itemElement.innerHTML = `
                <img src="/static/images/${item.image}" alt="${item.name}">
                <div class="cart-item-details">
                    <h4>${item.name}</h4>
                    <span class="cart-item-price">₹${item.price.toFixed(2)}</span>
                </div>
                <div class="cart-item-quantity">
                    <button class="remove-from-cart" data-id="${item.id}">-</button>
                    <span>${item.quantity}</span>
                    <button class="add-to-cart-again" data-id="${item.id}">+</button>
                </div>
            `;
            cartItemsContainer.appendChild(itemElement);
            total += item.price * item.quantity;
        });
        if (checkoutBtn) checkoutBtn.disabled = false;
    }
    cartTotalElement.textContent = `₹${total.toFixed(2)}`;
}

// Find this function in your script.js and replace it
function renderCheckout() {
    // --- Adapted to your HTML IDs (checkout-items and checkout-total) ---
    const checkoutItemsList = document.getElementById('checkout-items'); // UL list
    const checkoutTotalElement = document.getElementById('checkout-total'); // Span for total
    const billingForm = document.getElementById('billing-form');

    // Check if we are on the checkout page
    if (!checkoutItemsList || !checkoutTotalElement) {
        return; 
    }

    checkoutItemsList.innerHTML = '';
    let total = 0;

    if (cart.length === 0) {
        checkoutItemsList.innerHTML = '<p style="text-align:center;">Your cart is empty. Please add items from the restaurant menu.</p>';
        checkoutTotalElement.textContent = '₹0.00';
        if (billingForm) {
            billingForm.style.display = 'none';
        }
    } else {
        // Render list items
        cart.forEach(item => {
            const subtotal = item.price * item.quantity;
            total += subtotal;
            const listItem = document.createElement('li');
            // This formatting matches your old local storage script's output
            listItem.textContent = `${item.name} x${item.quantity} - ₹${subtotal.toFixed(2)}`;
            checkoutItemsList.appendChild(listItem);
        });
        checkoutTotalElement.textContent = `₹${total.toFixed(2)}`;
        if (billingForm) {
            billingForm.style.display = 'block';
        }
    }
}
// Function to get the cart from the server
async function fetchCart() {
    try {
        const response = await fetch('/api/get_cart');
        
        if (response.redirected) {
             cart = []; 
        } else if (response.ok) {
            cart = await response.json();
        }
        
        // **ALWAYS CALL BOTH DISPLAY FUNCTIONS AFTER FETCHING**
        updateCartDisplay(); // For the sidebar
        renderCheckout();    // For the dedicated checkout page
        
    } catch (error) {
        console.error('Error fetching cart:', error);
    }
}

// Function to add an item to the server-side cart
async function addToCart(item) {
    try {
        const response = await fetch('/api/add_to_cart', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(item)
        });
        
        if (response.redirected) {
            window.location.href = response.url;
            showToast("You must log in to add items to the cart.");
            return; 
        }

        if (response.ok) {
            const result = await response.json();
            showToast(result.message);
            fetchCart(); 

            // =========================================================
            //  <--- CRITICAL FIX: CALL RECOMMENDATION API --->
            // =========================================================
            if (item.id) {
                const recResponse = await fetch(`/api/recommend/food/${item.id}`);
                if (recResponse.ok) {
                    const recommendations = await recResponse.json();
                    // Display the recommendations in the pop-up
                    showRecommendationPopup(recommendations); 
                } else {
                    // Log error if recommendations fail but cart succeeded
                    console.error('Failed to fetch recommendations.');
                }
            }
            // =========================================================

        } else {
            showToast("Failed to add item to cart. Please log in first.");
        }
    } catch (error) {
        console.error('Error adding item to cart:', error);
        showToast("An unexpected error occurred. Please try again.");
    }
}

// Function to remove an item from the server-side cart
async function removeFromCart(id) {
    try {
        const response = await fetch('/api/remove_from_cart', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ id: id })
        });
        
        if (response.redirected) {
            window.location.href = response.url;
            showToast("Session expired. Please log in again.");
            return;
        }

        if (response.ok) {
            const result = await response.json();
            showToast(result.message);
            fetchCart();
        } else {
            showToast("Failed to remove item from cart.");
        }
    } catch (error) {
        console.error('Error removing item from cart:', error);
        showToast("An error occurred. Please try again.");
    }
}


openCartBtn?.addEventListener('click', () => {
    cartSidebar.classList.add('open');
});

closeCartBtn?.addEventListener('click', () => {
    cartSidebar.classList.remove('open');
});

document.addEventListener('click', (event) => {
    if (event.target.classList.contains('add-to-cart-btn')) {
        const id = parseInt(event.target.dataset.id);
        const name = event.target.dataset.name;
        const price = parseFloat(event.target.dataset.price);
        const image = event.target.dataset.image;
        // Pass the item object to the updated addToCart function
        addToCart({ id, name, price, image, quantity: 1 });
    }
    if (event.target.classList.contains('add-to-cart-again')) {
        const id = parseInt(event.target.dataset.id);
        const item = cart.find(i => i.id == id);
        if (item) {
            // Re-adding an item uses the same addToCart logic, which now triggers recommendation
            addToCart({ id: item.id, name: item.name, price: item.price, image: item.image });
        }
    }
    if (event.target.classList.contains('remove-from-cart')) {
        const id = parseInt(event.target.dataset.id);
        removeFromCart(id);
    }
});


checkoutBtn?.addEventListener('click', () => {
    window.location.href = '/checkout';
});

// Booking form submission (for rooms)
const bookingForm = document.getElementById('booking-form');
bookingForm?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const formData = new FormData(bookingForm);
    const data = Object.fromEntries(formData.entries());

    // Get the selected room's price from session storage
    data.total_price = sessionStorage.getItem('selectedRoomPrice');
    
    try {
        const response = await fetch('/submit_booking', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data),
        });

        const result = await response.json();
        if (result.success) {
            alert('Booking confirmed!');
            window.location.href = '/';
        } else {
            alert('Booking failed: ' + result.message);
        }
    } catch (error) {
        console.error('Error submitting booking:', error);
        alert('An error occurred during booking. Please try again.');
    }
});

// **CRITICAL: This ensures fetchCart (and thus renderCheckout) runs on page load**
document.addEventListener('DOMContentLoaded', fetchCart);

// Voice Assistant Logic (kept for completeness)
const voiceAssistantBtn = document.getElementById('voice-assistant-btn');
const voiceStatus = document.getElementById('voice-status');

if (voiceAssistantBtn && ('SpeechRecognition' in window || 'webkitSpeechRecognition' in window)) {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new SpeechRecognition();

    recognition.continuous = false;
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    voiceAssistantBtn.addEventListener('click', () => {
        voiceStatus.textContent = 'Listening...';
        voiceStatus.style.display = 'block';
        recognition.start();
    });

    recognition.onresult = (event) => {
        const command = event.results[0][0].transcript.toLowerCase();
        console.log('User said:', command);
        voiceStatus.textContent = `You said: "${command}"`;

        if (command.includes('home') || command.includes('go to home')) {
            window.location.href = '/';
        } else if (command.includes('restaurant') || command.includes('go to restaurant') || command.includes('menu')) {
            window.location.href = '/restaurant';
        } else if (command.includes('rooms') || command.includes('go to rooms')) {
            window.location.href = '/rooms';
        } else if (command.includes('book a room') || command.includes('book room')) {
            window.location.href = '/booking';
        } else if (command.includes('open cart') || command.includes('show my cart')) {
            const cartSidebar = document.getElementById('cart-sidebar');
            if (cartSidebar) cartSidebar.classList.add('open');
        } else {
            voiceStatus.textContent = 'Command not recognized. Try again.';
        }
    };

    recognition.onspeechend = () => {
        voiceStatus.style.display = 'none';
        recognition.stop();
    };

    recognition.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
        voiceStatus.textContent = 'Error recognizing speech.';
        setTimeout(() => voiceStatus.style.display = 'none', 3000);
    };

} else {
    // Hide button if API is not supported
    if (voiceAssistantBtn) {
        voiceAssistantBtn.style.display = 'none';
    }
    console.warn('Web Speech API is not supported in this browser.');
}