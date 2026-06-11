async function reverseGeocode(lat, lon) {
    try {
        const url = `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${lat}&lon=${lon}`;
        const response = await fetch(url, {
            headers: {
                "Accept": "application/json"
            }
        });

        const data = await response.json();

        if (data && data.display_name) {
            document.getElementById("location_text").value = data.display_name;
        }
    } catch (error) {
        console.error("Reverse geocoding failed:", error);
    }
}

function captureLocation() {
    const statusText = document.getElementById("gpsStatusText");

    if (!navigator.geolocation) {
        if (statusText) {
            statusText.textContent = "Geolocation is not supported by your browser.";
        }
        alert("Geolocation is not supported by your browser.");
        return;
    }

    if (statusText) {
        statusText.textContent = "Fetching GPS location...";
    }

    navigator.geolocation.getCurrentPosition(
        async function(position) {
            const lat = position.coords.latitude.toFixed(7);
            const lon = position.coords.longitude.toFixed(7);

            document.getElementById("latitude").value = lat;
            document.getElementById("longitude").value = lon;

            if (statusText) {
                statusText.textContent = "GPS captured successfully. Fetching location name...";
            }

            await reverseGeocode(lat, lon);

            if (statusText) {
                statusText.textContent = "GPS and nearby location captured successfully.";
            }
        },
        function(error) {
            if (statusText) {
                statusText.textContent = "Unable to retrieve your location. You can enter latitude and longitude manually.";
            }

            let message = "Unable to retrieve your location.";
            if (error.code === error.PERMISSION_DENIED) {
                message = "Location permission denied. Please allow location access.";
            } else if (error.code === error.POSITION_UNAVAILABLE) {
                message = "Location information is unavailable.";
            } else if (error.code === error.TIMEOUT) {
                message = "Location request timed out.";
            }

            alert(message);
        },
        {
            enableHighAccuracy: true,
            timeout: 10000,
            maximumAge: 0
        }
    );
}

document.addEventListener("DOMContentLoaded", function () {
    const imageInput = document.getElementById("imageInput");
    const imagePreview = document.getElementById("imagePreview");
    const previewText = document.getElementById("previewText");

    if (imageInput) {
        imageInput.addEventListener("change", function () {
            const file = this.files[0];

            if (file) {
                const reader = new FileReader();

                reader.onload = function (e) {
                    imagePreview.src = e.target.result;
                    imagePreview.style.display = "block";
                    previewText.style.display = "none";
                };

                reader.readAsDataURL(file);
            } else {
                imagePreview.src = "";
                imagePreview.style.display = "none";
                previewText.style.display = "block";
            }
        });
    }
});