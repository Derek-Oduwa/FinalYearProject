from django.http import HttpResponse
from django.shortcuts import render
from openai import OpenAI

client = OpenAI()
import os
from django.http import JsonResponse

def homepage(request):
    return render(request, 'home.html')

def about(request):
    return render(request, 'about.html')

def test_openai_api(request):
    try:
        response = client.completions.create(engine="text-davinci-003",
        prompt="Hello, OpenAI!",
        max_tokens=10)
        return JsonResponse({
            "success": True,
            "response_test": response.choices[0].text.strip()})
    except Exception as e:
        return JsonResponse({
            "success": False,
            "error": str(e)
        })