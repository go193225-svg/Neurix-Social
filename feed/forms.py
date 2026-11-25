from django import forms

from .models import Comment, Post, Report


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ("content", "privacy")
        widgets = {
            "content": forms.Textarea(
                attrs={
                    "rows": 3,
                    "maxlength": 5000,
                    "placeholder": "What's on your mind?",
                    "class": "post-input",
                }
            ),
            "privacy": forms.Select(attrs={"class": "select"}),
        }

    def clean_content(self):
        content = (self.cleaned_data.get("content") or "").strip()
        return content

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("content") and not self.files:
            raise forms.ValidationError("Write something or attach media.")
        return cleaned


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ("content",)
        widgets = {
            "content": forms.Textarea(
                attrs={"rows": 1, "maxlength": 2000, "placeholder": "Write a comment…"}
            )
        }

    def clean_content(self):
        content = (self.cleaned_data.get("content") or "").strip()
        if not content:
            raise forms.ValidationError("Comment cannot be empty.")
        return content


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ("reason", "details")
        widgets = {"details": forms.Textarea(attrs={"rows": 3, "maxlength": 1000})}
