from django.db import models


class ProviderType(models.TextChoices):
    DEPANNEUR = "DEPANNEUR", "Depanneur"
    MECHANIC = "MECHANIC", "Mechanic"


class RequestMode(models.TextChoices):
    LIVE_DISPATCH = "LIVE_DISPATCH", "Live Dispatch"
    MECHANIC_REQUEST = "MECHANIC_REQUEST", "Mechanic Request"


class ProblemType(models.TextChoices):
    BATTERY = "BATTERY", "Battery"
    ENGINE = "ENGINE", "Engine"
    TIRE = "TIRE", "Tire"
    FUEL = "FUEL", "Fuel"
    OTHER = "OTHER", "Other"


class RequestStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    ACCEPTED = "ACCEPTED", "Accepted"
    REFUSED = "REFUSED", "Refused"
    EN_ROUTE = "EN_ROUTE", "En Route"
    VEHICLE_PICKED_UP = "VEHICLE_PICKED_UP", "Vehicle Picked Up"
    AT_GARAGE = "AT_GARAGE", "At Garage"
    REPAIRING = "REPAIRING", "Repairing"
    COMPLETED = "COMPLETED", "Completed"
    CANCELLED = "CANCELLED", "Cancelled"


TERMINAL_STATUSES = frozenset(
    {
        RequestStatus.REFUSED,
        RequestStatus.COMPLETED,
        RequestStatus.CANCELLED,
    }
)

ACTIVE_TRACKING_STATUSES = frozenset(
    {
        RequestStatus.ACCEPTED,
        RequestStatus.EN_ROUTE,
        RequestStatus.VEHICLE_PICKED_UP,
        RequestStatus.AT_GARAGE,
        RequestStatus.REPAIRING,
    }
)

LIVE_DISPATCH_TRANSITIONS = {
    RequestStatus.PENDING: frozenset(
        {RequestStatus.ACCEPTED, RequestStatus.REFUSED, RequestStatus.CANCELLED}
    ),
    RequestStatus.ACCEPTED: frozenset(
        {RequestStatus.EN_ROUTE, RequestStatus.CANCELLED}
    ),
    RequestStatus.EN_ROUTE: frozenset({RequestStatus.COMPLETED}),
}

MECHANIC_REQUEST_TRANSITIONS = {
    RequestStatus.PENDING: frozenset(
        {RequestStatus.ACCEPTED, RequestStatus.REFUSED, RequestStatus.CANCELLED}
    ),
    RequestStatus.ACCEPTED: frozenset(
        {
            RequestStatus.EN_ROUTE,
            RequestStatus.VEHICLE_PICKED_UP,
            RequestStatus.AT_GARAGE,
            RequestStatus.REPAIRING,
            RequestStatus.COMPLETED,
            RequestStatus.CANCELLED,
        }
    ),
    RequestStatus.EN_ROUTE: frozenset(
        {
            RequestStatus.VEHICLE_PICKED_UP,
            RequestStatus.AT_GARAGE,
            RequestStatus.REPAIRING,
            RequestStatus.COMPLETED,
        }
    ),
    RequestStatus.VEHICLE_PICKED_UP: frozenset(
        {
            RequestStatus.AT_GARAGE,
            RequestStatus.REPAIRING,
            RequestStatus.COMPLETED,
        }
    ),
    RequestStatus.AT_GARAGE: frozenset(
        {RequestStatus.REPAIRING, RequestStatus.COMPLETED}
    ),
    RequestStatus.REPAIRING: frozenset({RequestStatus.COMPLETED}),
}

ALLOWED_TRANSITIONS_BY_MODE = {
    RequestMode.LIVE_DISPATCH: LIVE_DISPATCH_TRANSITIONS,
    RequestMode.MECHANIC_REQUEST: MECHANIC_REQUEST_TRANSITIONS,
}

WORKFLOW_STEP_ORDER = {
    RequestMode.LIVE_DISPATCH: [
        RequestStatus.PENDING,
        RequestStatus.ACCEPTED,
        RequestStatus.EN_ROUTE,
        RequestStatus.COMPLETED,
    ],
    RequestMode.MECHANIC_REQUEST: [
        RequestStatus.PENDING,
        RequestStatus.ACCEPTED,
        RequestStatus.EN_ROUTE,
        RequestStatus.VEHICLE_PICKED_UP,
        RequestStatus.AT_GARAGE,
        RequestStatus.REPAIRING,
        RequestStatus.COMPLETED,
    ],
}
