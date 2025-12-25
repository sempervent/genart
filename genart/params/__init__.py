"""Enhanced parameter space system with taxonomy and schema."""

from genart.params.schema import ParamSchema, SchemaRegistry
from genart.params.types import (
    Param,
    FloatParam,
    IntParam,
    BoolParam,
    ChoiceParam,
    StringParam,
    ColorParam,
    Vec2Param,
    Vec3Param,
    AngleParam,
    SeedParam,
    ImageSizeParam,
    TimeParam,
    ListParam,
    TupleParam,
    OneOfParam,
    ObjectParam,
)
from genart.params.distributions import (
    Distribution,
    Uniform,
    LogUniform,
    Normal,
    DiscreteWeighted,
    Grid,
)
from genart.params.normalize import canonicalize_params, param_hash
from genart.params.validate import validate_params, ConstraintViolation
from genart.params.export import export_schema_json, export_schema_markdown
from genart.params.sampler import Sampler, RandomSampler, LatinHypercubeSampler

__all__ = [
    # Core
    "ParamSchema",
    "SchemaRegistry",
    # Types
    "Param",
    "FloatParam",
    "IntParam",
    "BoolParam",
    "ChoiceParam",
    "StringParam",
    "ColorParam",
    "Vec2Param",
    "Vec3Param",
    "AngleParam",
    "SeedParam",
    "ImageSizeParam",
    "TimeParam",
    "ListParam",
    "TupleParam",
    "OneOfParam",
    "ObjectParam",
    # Distributions
    "Distribution",
    "Uniform",
    "LogUniform",
    "Normal",
    "DiscreteWeighted",
    "Grid",
    # Utilities
    "canonicalize_params",
    "param_hash",
    "validate_params",
    "ConstraintViolation",
    "export_schema_json",
    "export_schema_markdown",
    # Samplers
    "Sampler",
    "RandomSampler",
    "LatinHypercubeSampler",
]

