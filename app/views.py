from django.shortcuts import render
from django.core.files.storage import FileSystemStorage
from django.contrib.auth.decorators import login_required
from django.conf import settings
from pathlib import Path
from PIL import Image
import importlib.util
import numpy as np

# Create your views here.
def base(request):
    return render(request,"app/home.html")

# @login_required
def home(request):
    return render(request,"app/home1.html")

@login_required
def details(request):
    return render(request,"app/details.html")


class_labels = ['pituitary', 'glioma', 'notumor', 'meningioma']
_MODEL = None


class DummyModel:
    def predict(self, _img_array):
        return np.array([[0.25, 0.25, 0.25, 0.25]])


def get_model():
    global _MODEL
    if _MODEL is not None:
        return _MODEL

    model_path = Path(settings.BASE_DIR) / 'models' / 'model.h5'
    if not model_path.exists():
        _MODEL = DummyModel()
        return _MODEL

    if importlib.util.find_spec("tensorflow") is None:
        _MODEL = DummyModel()
        return _MODEL

    from tensorflow.keras.models import load_model

    _MODEL = load_model(model_path)
    return _MODEL


def predict_tumor(image_path):
    image_size = 128
    img = Image.open(image_path).convert("RGB")
    img = img.resize((image_size, image_size))
    img_array = np.array(img, dtype=np.float32) / 255.0
    img_array = np.expand_dims(img_array, axis=0)

    model = get_model()
    predictions = model.predict(img_array)
    predicted_class_index = np.argmax(predictions, axis=1)[0]
    confidence_score = np.max(predictions)

    if class_labels[predicted_class_index] == 'notumor':
        return "No Tumor", confidence_score
    else:
        return f"Tumor: {class_labels[predicted_class_index]}", confidence_score

@login_required
def detect(request):
    if request.method == 'POST' and request.FILES.get('file'):
        file = request.FILES['file']
        fs = FileSystemStorage()
        filename = fs.save(file.name, file)
        file_path = fs.path(filename)

        result, confidence = predict_tumor(file_path)

        return render(request, 'app/result.html', {
            'result': result,
            'confidence': f"{confidence * 100:.2f}",
            'file_path': fs.url(filename)
        })

    return render(request, 'app/result.html')






from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from .forms import RegisterForm, LoginForm

def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = RegisterForm()
    return render(request, 'app/register.html', {'form': form})

def user_login(request):
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')  # Redirect to dashboard or homepage
    else:
        form = LoginForm()
    return render(request, 'app/login.html', {'form': form})

def user_logout(request):
    logout(request)
    return redirect('/')
