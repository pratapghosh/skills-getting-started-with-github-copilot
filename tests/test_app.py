import pytest
from fastapi.testclient import TestClient
from src.app import app, activities


@pytest.fixture(autouse=True)
def reset_activities():
    """Reset activities to initial state before each test"""
    original_activities = {
        "Chess Club": {
            "description": "Learn strategies and compete in chess tournaments",
            "schedule": "Fridays, 3:30 PM - 5:00 PM",
            "max_participants": 12,
            "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
        },
        "Programming Class": {
            "description": "Learn programming fundamentals and build software projects",
            "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
            "max_participants": 20,
            "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
        },
    }
    activities.clear()
    activities.update(original_activities)
    yield
    activities.clear()
    activities.update(original_activities)


class TestGetActivities:
    """Test GET /activities endpoint"""

    def test_get_activities_returns_all_activities(self):
        """Should return all activities in the system"""
        # Arrange
        client = TestClient(app)

        # Act
        response = client.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert "Chess Club" in data
        assert "Programming Class" in data
        assert data["Chess Club"]["description"] == "Learn strategies and compete in chess tournaments"


class TestSignupForActivity:
    """Test POST /activities/{activity_name}/signup endpoint"""

    def test_signup_new_student_succeeds(self):
        """Should successfully register a new student for an activity"""
        # Arrange
        client = TestClient(app)
        new_email = "alice@mergington.edu"

        # Act
        response = client.post(
            "/activities/Chess Club/signup",
            params={"email": new_email}
        )

        # Assert
        assert response.status_code == 200
        assert response.json()["message"] == f"Signed up {new_email} for Chess Club"
        assert new_email in activities["Chess Club"]["participants"]

    def test_signup_duplicate_student_rejected(self):
        """Should reject signup if student is already registered"""
        # Arrange
        client = TestClient(app)
        existing_email = "michael@mergington.edu"

        # Act
        response = client.post(
            "/activities/Chess Club/signup",
            params={"email": existing_email}
        )

        # Assert
        assert response.status_code == 400
        assert response.json()["detail"] == "Student already signed up for this activity"

    def test_signup_nonexistent_activity_returns_404(self):
        """Should return 404 if activity does not exist"""
        # Arrange
        client = TestClient(app)
        email = "test@mergington.edu"

        # Act
        response = client.post(
            "/activities/Nonexistent Club/signup",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 404
        assert response.json()["detail"] == "Activity not found"

    def test_signup_multiple_students_succeeds(self):
        """Should allow multiple different students to sign up"""
        # Arrange
        client = TestClient(app)
        email1 = "alice@mergington.edu"
        email2 = "bob@mergington.edu"

        # Act
        response1 = client.post(
            "/activities/Chess Club/signup",
            params={"email": email1}
        )
        response2 = client.post(
            "/activities/Chess Club/signup",
            params={"email": email2}
        )

        # Assert
        assert response1.status_code == 200
        assert response2.status_code == 200
        assert email1 in activities["Chess Club"]["participants"]
        assert email2 in activities["Chess Club"]["participants"]


class TestRemoveParticipant:
    """Test DELETE /activities/{activity_name}/participants endpoint"""

    def test_remove_participant_succeeds(self):
        """Should successfully remove a registered participant"""
        # Arrange
        client = TestClient(app)
        email = "michael@mergington.edu"

        # Act
        response = client.delete(
            "/activities/Chess Club/participants",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 200
        assert response.json()["message"] == f"Removed {email} from Chess Club"
        assert email not in activities["Chess Club"]["participants"]

    def test_remove_nonexistent_participant_returns_404(self):
        """Should return 404 if participant is not registered"""
        # Arrange
        client = TestClient(app)
        email = "notregistered@mergington.edu"

        # Act
        response = client.delete(
            "/activities/Chess Club/participants",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 404
        assert response.json()["detail"] == "Participant not found"

    def test_remove_participant_from_nonexistent_activity_returns_404(self):
        """Should return 404 if activity does not exist"""
        # Arrange
        client = TestClient(app)
        email = "michael@mergington.edu"

        # Act
        response = client.delete(
            "/activities/Nonexistent Club/participants",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 404
        assert response.json()["detail"] == "Activity not found"

    def test_remove_participant_restores_availability(self):
        """Should increase available spots after removing a participant"""
        # Arrange
        client = TestClient(app)
        email = "michael@mergington.edu"
        activities_before = client.get("/activities").json()
        spots_before = activities_before["Chess Club"]["max_participants"] - len(
            activities_before["Chess Club"]["participants"]
        )

        # Act
        client.delete(
            "/activities/Chess Club/participants",
            params={"email": email}
        )
        activities_after = client.get("/activities").json()
        spots_after = activities_after["Chess Club"]["max_participants"] - len(
            activities_after["Chess Club"]["participants"]
        )

        # Assert
        assert spots_after == spots_before + 1
