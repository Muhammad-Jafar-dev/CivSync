"""
Business logic layer: Configuration module (UC-14 to UC-18).

All workflow rules of this module go here: departments, officer accounts,
categories, service areas and responsibility rules.
"""
from django.db.models import Case, When
from shapely.geometry import shape
from shapely.validation import explain_validity

from .models import Category, ServiceArea


def get_active_categories():
    """Return active categories A to Z by name, with Other last."""
    return Category.objects.filter(is_active=True).order_by(
        Case(When(name="Other", then=1), default=0),
        "name",
    )


def validate_boundary(boundary):
    """Return a list of problems with a GeoJSON polygon. An empty list means it is valid."""
    if not isinstance(boundary, dict) or boundary.get("type") != "Polygon":
        return ['The boundary must be a GeoJSON object with "type": "Polygon".']
    try:
        polygon = shape(boundary)
    except Exception as exc:  # malformed coordinates
        return [f"The coordinates could not be read: {exc}"]
    if not polygon.is_valid:
        return [f"The polygon is not valid: {explain_validity(polygon)}"]
    return []


def find_overlapping_area(boundary, exclude_id=None):
    """Return the first active service area that overlaps the given boundary, or None."""
    new_area = shape(boundary)
    for area in ServiceArea.objects.filter(is_active=True).exclude(id=exclude_id):
        if new_area.intersection(shape(area.boundary)).area > 0:
            return area
    return None
