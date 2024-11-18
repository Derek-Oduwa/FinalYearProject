document.addEventListener("DOMContentLoaded", function () {
    const menuButton = document.getElementById("menu-button");
    const navMenu = document.getElementById("nav-menu");
    const form = document.getElementById("cv-upload-form");

    // Check if the elements exist before adding event listeners
    if (menuButton && navMenu) {
        menuButton.addEventListener("click", function () {
            // Toggle the "active" class on the nav menu
            navMenu.classList.toggle("active");
        });
    }

    // Event listener for the form submission
    form.addEventListener("submit", function (event) {
        event.preventDefault(); // Prevent the default form submission

        // Call the uploadFiles function
        uploadFiles(form);
    });
});

function uploadFiles(form) {
    const loadingIndicator = document.getElementById("loading-indicator");
    const comparisonResultDiv = document.getElementById("comparison-results");
    const errorMessage = document.getElementById("error-message");

    // Ensure loading indicator is hidden initially
    loadingIndicator.style.display = "none";

    // Clear any previous error messages
    errorMessage.style.display = "none";
    errorMessage.innerText = "";

    // Show the loading indicator
    loadingIndicator.style.display = "block";

    // Create a FormData object to capture the files and other form data
    const formData = new FormData(form);

    // Create a new XMLHttpRequest object
    const xhr = new XMLHttpRequest();

    // Set up the request (POST request to the form action URL)
    xhr.open("POST", form.action, true);

    // Set up an event listener for when the request is complete
    xhr.onreadystatechange = function () {
        if (xhr.readyState === 4) {
            loadingIndicator.style.display = "none";
    
            console.log("Response from server:", xhr.responseText);
    
            if (xhr.status === 200) {
                try {
                    const response = JSON.parse(xhr.responseText);
                    if (response["comparison_result"]) {
                        comparisonResultDiv.innerHTML = response["comparison_result"];
                    } else {
                        errorMessage.style.display = "block";
                        errorMessage.innerText = "Unexpected response format.";
                    }
                } catch (e) {
                    errorMessage.style.display = "block";
                    errorMessage.innerText = "Failed to parse server response.";
                    console.error("JSON parsing error:", e);
                }
            } else {
                errorMessage.style.display = "block";
                errorMessage.innerText = "An error occurred. Please try again.";
            }
        }
    };

    // Send the FormData (which contains the files and other form fields)
    xhr.send(formData);
}
