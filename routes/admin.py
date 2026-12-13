
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from config import get_db_connection

admin = Blueprint("admin", __name__)


# =====================================
# ADMIN ACCESS
# =====================================
def admin_required():
    return (
        "user_id" in session
        and session.get("role") == "admin"
    )


# =====================================
# ADMIN DASHBOARD
# =====================================
@admin.route("/admin/dashboard")
def dashboard():

    if not admin_required():
        return redirect(url_for("auth.login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) AS total FROM users")
        total_users = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM rooms")
        total_rooms = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM reservations")
        total_reservations = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM reservations
            WHERE status = 'pending'
        """)
        pending_reservations = cursor.fetchone()["total"]

        return render_template(
            "admin/dashboard.html",
            total_users=total_users,
            total_rooms=total_rooms,
            total_reservations=total_reservations,
            pending_reservations=pending_reservations
        )

    except Exception as e:
        print("DASHBOARD ERROR:", e)
        flash("Unable to load dashboard statistics.", "error")
        return redirect(url_for("auth.login"))

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# =====================================
# MANAGE ROOMS
# =====================================
@admin.route("/admin/rooms", methods=["GET", "POST"])
def manage_rooms():

    if not admin_required():
        return redirect(url_for("auth.login"))

    if request.method == "POST":

        room_name = request.form.get("room_name", "").strip()
        description = request.form.get("description", "").strip()
        capacity_input = request.form.get("capacity", "").strip()
        location = request.form.get("location", "").strip()

        # ROOM NAME AND LOCATION ARE REQUIRED
        if not room_name or not location:
            flash("Please enter the room name and location.", "error")
            return redirect(url_for("admin.manage_rooms"))

        # CAPACITY IS OPTIONAL
        if capacity_input:

            try:
                capacity = int(capacity_input)

                if capacity <= 0:
                    flash("Capacity must be greater than zero.", "error")
                    return redirect(url_for("admin.manage_rooms"))

            except ValueError:
                flash("Please enter a valid capacity.", "error")
                return redirect(url_for("admin.manage_rooms"))

        else:
            capacity = None

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO rooms
                (room_name, description, capacity, location)
                VALUES (%s, %s, %s, %s)
            """, (
                room_name,
                description or None,
                capacity,
                location
            ))

            connection.commit()
            flash("Room added successfully!", "success")

        except Exception as e:
            if connection:
                connection.rollback()

            print("ADD ROOM ERROR:", e)
            flash("Something went wrong while adding the room.", "error")

        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

        return redirect(url_for("admin.manage_rooms"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM rooms
            ORDER BY id DESC
        """)

        rooms = cursor.fetchall()

        return render_template(
            "admin/manage_rooms.html",
            rooms=rooms
        )

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# =====================================
# EDIT ROOM
# =====================================
@admin.route("/admin/rooms/edit/<int:room_id>", methods=["GET", "POST"])
def edit_room(room_id):

    if not admin_required():
        return redirect(url_for("auth.login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            room_name = request.form.get("room_name", "").strip()
            description = request.form.get("description", "").strip()
            capacity_input = request.form.get("capacity", "").strip()
            location = request.form.get("location", "").strip()

            if not room_name or not location:
                flash("Please enter the room name and location.", "error")
                return redirect(url_for("admin.edit_room", room_id=room_id))

            # OPTIONAL CAPACITY
            if capacity_input:

                try:
                    capacity = int(capacity_input)

                    if capacity <= 0:
                        flash("Capacity must be greater than zero.", "error")
                        return redirect(url_for("admin.edit_room", room_id=room_id))

                except ValueError:
                    flash("Please enter a valid capacity.", "error")
                    return redirect(url_for("admin.edit_room", room_id=room_id))

            else:
                capacity = None

            cursor.execute("""
                UPDATE rooms
                SET room_name = %s,
                    description = %s,
                    capacity = %s,
                    location = %s
                WHERE id = %s
            """, (
                room_name,
                description or None,
                capacity,
                location,
                room_id
            ))

            connection.commit()

            if cursor.rowcount > 0:
                flash("Room updated successfully!", "success")
            else:
                flash("No changes made or room not found.", "error")

            return redirect(url_for("admin.manage_rooms"))

        cursor.execute("""
            SELECT *
            FROM rooms
            WHERE id = %s
        """, (room_id,))

        room = cursor.fetchone()

        if not room:
            flash("Room not found.", "error")
            return redirect(url_for("admin.manage_rooms"))

        return render_template(
            "admin/edit_room.html",
            room=room
        )

    except Exception as e:
        if connection:
            connection.rollback()

        print("EDIT ROOM ERROR:", e)
        flash("Something went wrong while editing the room.", "error")
        return redirect(url_for("admin.manage_rooms"))

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# =====================================
# CHANGE ROOM STATUS
# =====================================
@admin.route("/admin/rooms/status/<int:room_id>", methods=["POST"])
def change_room_status(room_id):

    if not admin_required():
        return redirect(url_for("auth.login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT status
            FROM rooms
            WHERE id = %s
        """, (room_id,))

        room = cursor.fetchone()

        if not room:
            flash("Room not found.", "error")

        else:
            new_status = (
                "unavailable"
                if room["status"] == "available"
                else "available"
            )

            cursor.execute("""
                UPDATE rooms
                SET status = %s
                WHERE id = %s
            """, (new_status, room_id))

            connection.commit()

            flash(
                f"Room status changed to {new_status}!",
                "success"
            )

    except Exception as e:
        if connection:
            connection.rollback()

        print("CHANGE ROOM STATUS ERROR:", e)
        flash("Unable to change room status.", "error")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return redirect(url_for("admin.manage_rooms"))


# =====================================
# DELETE ROOM
# =====================================
@admin.route("/admin/rooms/delete/<int:room_id>", methods=["POST"])
def delete_room(room_id):

    if not admin_required():
        return redirect(url_for("auth.login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT id
            FROM rooms
            WHERE id = %s
        """, (room_id,))

        room = cursor.fetchone()

        if not room:
            flash("Room not found.", "error")

        else:
            cursor.execute("""
                SELECT id
                FROM reservations
                WHERE room_id = %s
                LIMIT 1
            """, (room_id,))

            existing_reservation = cursor.fetchone()

            if existing_reservation:
                flash(
                    "Cannot delete this room because it has reservation records.",
                    "error"
                )

            else:
                cursor.execute("""
                    DELETE FROM rooms
                    WHERE id = %s
                """, (room_id,))

                connection.commit()
                flash("Room deleted successfully!", "success")

    except Exception as e:
        if connection:
            connection.rollback()

        print("DELETE ROOM ERROR:", e)
        flash("Something went wrong while deleting the room.", "error")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return redirect(url_for("admin.manage_rooms"))


# =====================================
# VIEW ALL RESERVATION REQUESTS
# =====================================
@admin.route("/admin/reservations")
def reservations():

    if not admin_required():
        return redirect(url_for("auth.login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                reservations.id,
                reservations.reservation_date,
                reservations.start_time,
                reservations.end_time,
                reservations.purpose,
                reservations.status,
                users.fullname,
                users.email,
                rooms.room_name
            FROM reservations
            INNER JOIN users
                ON reservations.user_id = users.id
            INNER JOIN rooms
                ON reservations.room_id = rooms.id
            ORDER BY reservations.created_at DESC
        """)

        reservation_list = cursor.fetchall()

        return render_template(
            "admin/reservations.html",
            reservations=reservation_list
        )

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# =====================================
# APPROVE RESERVATION
# =====================================
@admin.route("/admin/reservations/approve/<int:reservation_id>", methods=["POST"])
def approve_reservation(reservation_id):

    if not admin_required():
        return redirect(url_for("auth.login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM reservations
            WHERE id = %s
            AND status = 'pending'
        """, (reservation_id,))

        reservation = cursor.fetchone()

        if not reservation:
            flash("Reservation not found or already processed.", "error")

        else:
            cursor.execute("""
                SELECT id
                FROM reservations
                WHERE room_id = %s
                AND reservation_date = %s
                AND status = 'approved'
                AND id != %s
                AND start_time < %s
                AND end_time > %s
            """, (
                reservation["room_id"],
                reservation["reservation_date"],
                reservation_id,
                reservation["end_time"],
                reservation["start_time"]
            ))

            conflict = cursor.fetchone()

            if conflict:
                flash(
                    "Cannot approve. Another approved reservation overlaps this schedule.",
                    "error"
                )

            else:
                cursor.execute("""
                    UPDATE reservations
                    SET status = 'approved'
                    WHERE id = %s
                    AND status = 'pending'
                """, (reservation_id,))

                connection.commit()
                flash("Reservation approved successfully!", "success")

    except Exception as e:
        if connection:
            connection.rollback()

        print("APPROVE RESERVATION ERROR:", e)
        flash("Something went wrong while approving the reservation.", "error")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return redirect(url_for("admin.reservations"))


# =====================================
# REJECT RESERVATION
# =====================================
@admin.route("/admin/reservations/reject/<int:reservation_id>", methods=["POST"])
def reject_reservation(reservation_id):

    if not admin_required():
        return redirect(url_for("auth.login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE reservations
            SET status = 'rejected'
            WHERE id = %s
            AND status = 'pending'
        """, (reservation_id,))

        connection.commit()

        if cursor.rowcount > 0:
            flash("Reservation rejected.", "success")
        else:
            flash("Reservation not found or already processed.", "error")

    except Exception as e:
        if connection:
            connection.rollback()

        print("REJECT RESERVATION ERROR:", e)
        flash("Something went wrong while rejecting the reservation.", "error")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return redirect(url_for("admin.reservations"))


# =====================================
# DELETE RESERVATION
# =====================================
@admin.route("/admin/reservations/delete/<int:reservation_id>", methods=["POST"])
def delete_reservation(reservation_id):

    if not admin_required():
        return redirect(url_for("auth.login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM reservations
            WHERE id = %s
        """, (reservation_id,))

        connection.commit()

        if cursor.rowcount > 0:
            flash("Reservation deleted successfully!", "success")
        else:
            flash("Reservation not found.", "error")

    except Exception as e:
        if connection:
            connection.rollback()

        print("DELETE RESERVATION ERROR:", e)
        flash("Something went wrong while deleting the reservation.", "error")

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return redirect(url_for("admin.reservations"))


# =====================================
# MANAGE USERS
# =====================================
@admin.route("/admin/users")
def manage_users():

    if not admin_required():
        return redirect(url_for("auth.login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, fullname, email, role, created_at
            FROM users
            ORDER BY created_at DESC
        """)

        users = cursor.fetchall()

        return render_template(
            "admin/manage_users.html",
            users=users
        )

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
