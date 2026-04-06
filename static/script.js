["soil", "temp", "humidity"].forEach(id => {
  document.getElementById(id).oninput = function() {
    document.getElementById(id + "Val").innerText = this.value;
  };
});

function predict() {
  fetch("/predict", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      soil: document.getElementById("soil").value,
      temp: document.getElementById("temp").value,
      humidity: document.getElementById("humidity").value,
      crop: document.getElementById("crop").value
    })
  })
  .then(res => res.json())
  .then(data => {
    document.getElementById("result").innerText =
      `Water Needed: ${data.water}%`;
  });
}