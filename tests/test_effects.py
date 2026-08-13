from effects.particles import ParticleSystem


def test_particle_limit_and_cleanup():
    p=ParticleSystem(10);p.emit(0,0,50)
    assert len(p.items)==10
    p.update(2)
    assert p.items==[]
