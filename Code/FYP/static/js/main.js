document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("cv-upload-form");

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

    // Retrieve the CSRF token
    const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]").value;

    // Show the loading indicator
    loadingIndicator.style.display = "block";

    // Create a FormData object to capture the files and other form data
    const formData = new FormData(form);

    // Create a new XMLHttpRequest object
    const xhr = new XMLHttpRequest();

    // Set up the request (POST request to the form action URL)
    xhr.open("POST", form.action, true);

    // Set the CSRF token in the request headers
    xhr.setRequestHeader("X-CSRFToken", csrfToken);

    // Set up an event listener for when the request is complete
    xhr.onreadystatechange = function () {
        if (xhr.readyState === 4) {
            loadingIndicator.style.display = "none";

            if (xhr.status === 200) {
                try {
                    const response = JSON.parse(xhr.responseText);
                    if (response.redirect_url) {
                        // Redirect to the compare results page
                        window.location.href = response.redirect_url;
                    } else if (response.comparison_result) {
                        comparisonResultDiv.innerHTML = `<p>${response.comparison_result}</p>`;
                        comparisonResultDiv.style.display = "block";
                    } else if (response.error) {
                        errorMessage.style.display = "block";
                        errorMessage.innerText = response.error;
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
                errorMessage.innerText = `Error: ${xhr.statusText} (${xhr.status})`;
            }
        }
    };

    // Send the FormData (which contains the files and other form fields)
    xhr.send(formData);
}