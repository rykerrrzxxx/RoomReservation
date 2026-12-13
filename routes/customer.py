
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from config import get_db_connection
from datetime import datetime, date, timedelta

customer = Blueprint("customer", __name__)


# =====================================
# FORMAT TIME TO AM / PM
# =====================================
def format_time(value):

    if isinstance(value, timedelta):
        total_seconds = int(value.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60

    elif isinstance(value, str):

        try:
            parsed_time = datetime.strptime(
                value, "%H:%M:%S"
            ).time()

        except ValueError:
            parsed_time = datetime.strptime(
                value, "%H:%M"
            ).time()

        hours = parsed_time.hour
        minutes = parsed_time.minute

    else:
        hours = value.hour
        minutes = value.minute

    period = "AM" if hours < 12 else "PM"
    display_hour = hours % 12

    if display_hour == 0:
        display_hour = 12

    return f"{display_hour}:{minutes:02d} {period}"


# =====================================
# CUSTOMER AUTHENTICATION
# =====================================
def customer_required():
    return (
        "user_id" in session
        and session.get("role") == "customer"
    )


# =====================================
# CUSTOMER DASHBOARD
# =====================================
@customer.route("/customer/dashboard")
def dashboard():

    if not customer_required():
        return redirect(url_for("auth.login"))

    return render_template("customer/dashboard.html")


# =====================================
# VIEW AVAILABLE ROOMS
# =====================================
@customer.route("/customer/rooms")
def rooms():

    if not customer_required():
        return redirect(url_for("auth.login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM rooms
            WHERE status = 'available'
            ORDER BY room_name ASC
        """)

        rooms = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "customer/rooms.html",
        rooms=rooms
    )


# =====================================
# CREATE RESERVATION
# =====================================
@customer.route("/customer/reservation", methods=["GET", "POST"])
def reservation():

    if not customer_required():
        return redirect(url_for("auth.login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":

        room_id = request.form.get("room_id")
        reservation_date = request.form.get("reservation_date")
        start_time = request.form.get("start_time")
        end_time = request.form.get("end_time")
        purpose = request.form.get("purpose", "").strip()

        try:
            selected_date = datetime.strptime(
                reservation_date, "%Y-%m-%d"
            ).date()

            start = datetime.strptime(
                start_time, "%H:%M"
            ).time()

            end = datetime.strptime(
                end_time, "%H:%M"
            ).time()

            if selected_date < date.today():

                flash(
                    "Please select today or a future date.",
                    "error"
                )

            elif end <= start:

                flash(
                    "End time must be later than start time.",
                    "error"
                )

            elif not purpose:

                flash(
                    "Please enter the purpose.",
                    "error"
                )

            else:

                cursor.execute("""
                    SELECT id
                    FROM rooms
                    WHERE id = %s
                    AND status = 'available'
                """, (room_id,))

                room = cursor.fetchone()

                if not room:

                    flash(
                        "Selected room is not available.",
                        "error"
                    )

                else:

                    cursor.execute("""
                        SELECT id
                        FROM reservations
                        WHERE room_id = %s
                        AND reservation_date = %s
                        AND status = 'approved'
                        AND start_time < %s
                        AND end_time > %s
                    """, (
                        room_id,
                        reservation_date,
                        end_time,
                        start_time
                    ))

                    conflict = cursor.fetchone()

                    if conflict:

                        flash(
                            "This room is already reserved during that time.",
                            "error"
                        )

                    else:

                        cursor.execute("""
                            INSERT INTO reservations
                            (
                                user_id,
                                room_id,
                                reservation_date,
                                start_time,
                                end_time,
                                purpose
                            )
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """, (
                            session["user_id"],
                            room_id,
                            reservation_date,
                            start_time,
                            end_time,
                            purpose
                        ))

                        connection.commit()

                        flash(
                            "Reservation request submitted successfully!",
                            "success"
                        )

                        cursor.close()
                        connection.close()

                        return redirect(
                            url_for("customer.my_reservations")
                        )

        except (ValueError, TypeError):

            flash(
                "Please enter valid reservation details.",
                "error"
            )

        except Exception:

            connection.rollback()

            flash(
                "Something went wrong. Please try again.",
                "error"
            )

    cursor.execute("""
        SELECT *
        FROM rooms
        WHERE status = 'available'
        ORDER BY room_name ASC
    """)

    rooms = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "customer/reservation.html",
        rooms=rooms,
        today=date.today().isoformat()
    )


# =====================================
# MY RESERVATIONS
# =====================================
@customer.route("/customer/my-reservations")
def my_reservations():

    if not customer_required():
        return redirect(url_for("auth.login"))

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
            rooms.room_name
        FROM reservations
        INNER JOIN rooms
            ON reservations.room_id = rooms.id
        WHERE reservations.user_id = %s
        ORDER BY reservations.created_at DESC
    """, (session["user_id"],))

    reservations = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "customer/my_reservations.html",
        reservations=reservations
    )


# =====================================
# ROOM AVAILABILITY
# =====================================
@customer.route("/customer/availability")
def availability():

    if not customer_required():
        return redirect(url_for("auth.login"))

    selected_date = request.args.get(
        "date",
        date.today().isoformat()
    )

    try:
        parsed_date = datetime.strptime(
            selected_date, "%Y-%m-%d"
        ).date()

        if parsed_date < date.today():
            selected_date = date.today().isoformat()

    except (ValueError, TypeError):
        selected_date = date.today().isoformat()

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # GET AVAILABLE ROOMS
        cursor.execute("""
            SELECT id, room_name
            FROM rooms
            WHERE status = 'available'
            ORDER BY room_name ASC
        """)

        rooms = cursor.fetchall()

        # GET APPROVED RESERVATIONS
        cursor.execute("""
            SELECT
                reservations.room_id,
                reservations.start_time,
                reservations.end_time,
                rooms.room_name
            FROM reservations
            INNER JOIN rooms
                ON reservations.room_id = rooms.id
            WHERE reservations.reservation_date = %s
            AND reservations.status = 'approved'
            ORDER BY reservations.start_time ASC
        """, (selected_date,))

        bookings = cursor.fetchall()

        # CONVERT TIME TO AM / PM
        for booking in bookings:

            booking["start_time_display"] = format_time(
                booking["start_time"]
            )

            booking["end_time_display"] = format_time(
                booking["end_time"]
            )

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "customer/availability.html",
        rooms=rooms,
        bookings=bookings,
        selected_date=selected_date
    )


# =====================================
# CANCEL RESERVATION
# =====================================
@customer.route(
    "/customer/cancel-reservation/<int:reservation_id>",
    methods=["POST"]
)
def cancel_reservation(reservation_id):

    if not customer_required():
        return redirect(url_for("auth.login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # CHECK RESERVATION OWNER AND STATUS
        cursor.execute("""
            SELECT id, status
            FROM reservations
            WHERE id = %s
            AND user_id = %s
        """, (
            reservation_id,
            session["user_id"]
        ))

        reservation = cursor.fetchone()

        if not reservation:

            flash(
                "Reservation not found.",
                "error"
            )

        elif reservation["status"] != "pending":

            flash(
                "Only pending reservations can be cancelled.",
                "error"
            )

        else:

            cursor.execute("""
                UPDATE reservations
                SET status = 'cancelled'
                WHERE id = %s
                AND user_id = %s
                AND status = 'pending'
            """, (
                reservation_id,
                session["user_id"]
            ))

            connection.commit()

            if cursor.rowcount == 1:
                flash(
                    "Reservation cancelled successfully!",
                    "success"
                )
            else:
                flash(
                    "Reservation could not be cancelled. Please try again.",
                    "error"
                )

    except Exception:

        connection.rollback()

        flash(
            "Something went wrong while cancelling the reservation.",
            "error"
        )

    finally:
        cursor.close()
        connection.close()

    return redirect(
        url_for("customer.my_reservations")
    )
